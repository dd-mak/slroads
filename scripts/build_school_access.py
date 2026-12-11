#!/usr/bin/env python3
"""Build a Freetown school-access snapshot from a matched OSM PBF and schools file."""
import argparse
import base64
import heapq
import json
import math
from collections import defaultdict
from pathlib import Path

import osmium
from shapely.geometry import LineString, Point, box, shape
from shapely.strtree import STRtree

from build_schools import BBOX, inside, norm

BANDS = [400, 800, 1200, 1600]
BUFFER = 0.018  # ~2 km exterior network, not additional school destinations
SNAP_MAX_M = 60
X_SCALE = 111195 * math.cos(math.radians(8.46))
Y_SCALE = 111195
WALK = set("trunk trunk_link primary primary_link secondary secondary_link tertiary tertiary_link unclassified residential living_street service track pedestrian footway path steps corridor cycleway bridleway road".split())
ALLOW = {"yes", "designated", "permissive", "official"}
DENY = {"no", "private", "use_sidepath", "destination", "customers", "delivery", "permit", "agricultural", "forestry", "military"}
HARD_BARRIERS = {"wall", "fence", "retaining_wall", "hedge", "ditch", "jersey_barrier", "debris", "block"}


def metric(lon, lat):
    return ((lon - BBOX[0]) * X_SCALE, (lat - BBOX[1]) * Y_SCALE)


def degrees(x, y):
    return (round(x / X_SCALE + BBOX[0], 6), round(y / Y_SCALE + BBOX[1], 6))


def direction(tags):
    """Return allowed direction(s); generic vehicle one-way does not apply to feet."""
    highway = tags.get("highway")
    foot = tags.get("foot")
    if highway not in WALK and not (highway in {"motorway", "motorway_link"} and foot in ALLOW):
        return False, False
    if foot in DENY or (foot not in ALLOW and tags.get("access") in DENY):
        return False, False
    one = tags.get("oneway:foot")
    forward = one != "-1" and tags.get("foot:forward") not in DENY
    reverse = one not in {"yes", "1", "true"} and tags.get("foot:backward") not in DENY
    return forward, reverse


def barrier(tags):
    foot = tags.get("foot")
    if tags.get("locked") == "yes" or foot in DENY:
        return True
    return foot not in ALLOW and (tags.get("access") in DENY or tags.get("barrier") in HARD_BARRIERS)


class Collect(osmium.SimpleHandler):
    factory = osmium.geom.GeoJSONFactory()

    def __init__(self):
        super().__init__()
        self.edges, self.universities, self.campuses = [], [], {}
        self.blocked, self.entrances = set(), []

    def node(self, n):
        if not n.location.valid():
            return
        west, south, east, north = BBOX
        if not (west-BUFFER <= n.lon <= east+BUFFER and south-BUFFER <= n.lat <= north+BUFFER):
            return
        if barrier(n.tags):
            self.blocked.add(n.id)
        if not inside(n.lon, n.lat):
            return
        kind = n.tags.get("amenity")
        if kind == "university":
            self.universities.append(("node", n.id, n.tags.get("name", ""), Point(n.lon, n.lat), None))
        ent = n.tags.get("entrance")
        if ent in {"yes", "main"} and n.id not in self.blocked:
            self.entrances.append((n.id, n.lon, n.lat))

    def way(self, w):
        forward, reverse = direction(w.tags)
        if not (forward or reverse):
            return
        west, south, east, north = BBOX
        last = None
        for n in w.nodes:
            if not n.location.valid():
                last = None
                continue
            lon, lat = n.lon, n.lat
            if not (west - BUFFER <= lon <= east + BUFFER and south - BUFFER <= lat <= north + BUFFER):
                last = None
                continue
            x, y = metric(lon, lat)
            point = (n.ref, x, y)
            if last is not None and last[0] != n.ref:
                dist = math.hypot(x-last[1], y-last[2])
                if dist > 0.01:
                    self.edges.append((last, point, dist, forward, reverse))
            last = point

    def area(self, a):
        kind = a.tags.get("amenity")
        if kind not in {"school", "university"}:
            return
        geometry = shape(json.loads(self.factory.create_multipolygon(a)))
        if geometry.is_empty:
            return
        point = geometry.representative_point()
        if not inside(point.x, point.y):
            return
        osa = "way" if a.from_way() else "relation"
        if kind == "university":
            self.universities.append((osa, a.orig_id(), a.tags.get("name", ""), point, geometry))
        else:
            self.campuses[(osa, a.orig_id())] = geometry


def university_places(records):
    """Prefer mapped campuses over duplicate named nodes and group nearby same names."""
    records.sort(key=lambda r: (r[4] is None, r[0], r[1]))
    out = []
    for typ, oid, name, pt, _ in records:
        key = norm(name)
        if key and any(norm(p["name"]) == key and math.dist(metric(pt.x, pt.y), metric(p["lon"], p["lat"])) <= 175
                       for p in out):
            continue
        out.append(dict(kind="university", osm_type=typ, osm_id=oid, name=name,
                        lon=round(pt.x, 7), lat=round(pt.y, 7)))
    return out


def shortest(edges, anchors):
    """Distance FROM a graph node TO a school: traverse arc directions in reverse."""
    back = defaultdict(list)
    for u, v, length, ab, ba in edges:
        if ab:
            back[v[0]].append((u[0], length))
        if ba:
            back[u[0]].append((v[0], length))
    best = {}
    heap = []

    def relax(node, cost, record):
        if node not in best or cost < best[node][0]:
            best[node] = (cost, record)
            heapq.heappush(heap, (cost, node, record))

    for i, school, along, offset in anchors:
        u, v, length, ab, ba = edges[i]
        if ab or along <= 1e-7:
            relax(u[0], offset+along, school)
        if ba or length-along <= 1e-7:
            relax(v[0], offset+length-along, school)
    while heap:
        dist, node, record = heapq.heappop(heap)
        if (dist, record) != best[node]:
            continue
        for prev, weight in back[node]:
            relax(prev, dist+weight, record)
    return best


def distance_on_edge(edge, t, routes, same_edge):
    u, v, length, ab, ba = edge
    along = t*length
    options = []
    if ba and u[0] in routes:
        options.append(routes[u[0]][0]+along)
    if ab and v[0] in routes:
        options.append(routes[v[0]][0]+length-along)
    for anchor_along, offset in same_edge:
        if (anchor_along <= along and ba) or (anchor_along >= along and ab) or anchor_along == along:
            options.append(abs(anchor_along-along)+offset)
    return min(options, default=None)


def pack_edges(edges):
    """Serialize 6-decimal coordinates using signed delta varints and unsigned distance."""
    def put(value):
        while value > 127:
            buffer.append((value & 127) | 128)
            value >>= 7
        buffer.append(value)

    def signed(value):
        put(value * 2 if value >= 0 else -value * 2 - 1)

    buffer = bytearray()
    coords = sorted((round(a * 1e6), round(b * 1e6), round(c * 1e6), round(d * 1e6),
                     0 if metres is None else metres+1) for a,b,c,d,metres in edges)
    xprev = yprev = 0
    for x,y,z,w,metres in coords:
        signed(x-xprev)
        signed(y-yprev)
        signed(z-x)
        signed(w-y)
        put(metres)
        xprev, yprev = x, y
    return base64.b64encode(buffer).decode("ascii")


def school_access(extract, schools, output):
    with osmium.io.Reader(str(extract)) as reader:
        date = reader.header().get("osmosis_replication_timestamp")
    saved = json.loads(schools.read_text(encoding="utf-8"))
    if not date or saved.get("updated") != date or tuple(saved.get("bbox", ())) != BBOX:
        raise ValueError("School destination snapshot must match source timestamp and study window")
    places = [{**p, "kind": "school"} for p in saved["points"]]
    for p in places:
        p.pop("amenity", None)
        p.pop("merged", None)
    n_schools = len(places)
    if n_schools < 25:
        raise ValueError("Insufficient school data")
    c = Collect()
    c.apply_file(str(extract), locations=True, idx="flex_mem")
    places.extend(university_places(c.universities))
    edges = [edge for edge in c.edges if edge[0][0] not in c.blocked and edge[1][0] not in c.blocked]
    if len(edges) < 500:
        raise ValueError("Insufficient walking network geometry")
    ls = [LineString([e[0][1:], e[1][1:]]) for e in edges]
    index = STRtree(ls)
    anchors, edge_anchors = [], defaultdict(list)
    entrance_points = [(nid, Point(lon,lat), Point(*metric(lon,lat))) for nid,lon,lat in c.entrances]
    for school, p in enumerate(places[:n_schools]):
        area = c.campuses.get((p["osm_type"], p["osm_id"]))
        sources = []
        if area is not None:
            for _, geo, xy in entrance_points:
                if area.boundary.distance(geo) <= 0.000027:
                    candidates, distances = index.query_nearest(xy, max_distance=18, return_distance=True)
                    if len(candidates):
                        edge_i = int(candidates[0])
                        sources.append((edge_i, ls[edge_i].project(xy), float(distances[0])))
        if not sources:
            pt = Point(*metric(p["lon"], p["lat"]))
            candidates, distances = index.query_nearest(pt, max_distance=SNAP_MAX_M, return_distance=True)
            if len(candidates):
                edge_i = int(candidates[0])
                sources.append((edge_i, ls[edge_i].project(pt), float(distances[0])))
        for edge_i, along, offset in sources:
            anchors.append((edge_i, school, along, offset))
            edge_anchors[edge_i].append((along,offset))
    connected = {a[1] for a in anchors}
    for i, place in enumerate(places[:n_schools]):
        place["connected"] = i in connected
    routes = shortest(edges, anchors)
    bbox_xy = box(*metric(*BBOX[:2]), *metric(*BBOX[2:]))
    output_edges = []
    bands = [0]*(len(BANDS)+2)
    band_metres = [0.] * len(bands)
    for i, (edge, geom) in enumerate(zip(edges, ls, strict=True)):
        clipped = geom.intersection(bbox_xy)
        if clipped.geom_type != "LineString" or clipped.is_empty:
            continue
        a, b = clipped.coords[0], clipped.coords[-1]
        d1, d2 = degrees(*a), degrees(*b)
        if d1 == d2:
            continue
        t = geom.project(clipped.interpolate(.5, normalized=True), normalized=True)
        d = distance_on_edge(edge, t, routes, edge_anchors.get(i, ()))
        metres = None if d is None else round(d)
        bidx = len(BANDS)+1 if metres is None else sum(metres > cut for cut in BANDS)
        bands[bidx] += 1
        band_metres[bidx] += clipped.length
        output_edges.append([*d1, *d2, metres])
    stats = {"schools": n_schools, "universities": len(places)-n_schools,
             "connected_schools": len(connected), "edge_count": len(output_edges),
             "edge_bands": bands, "edge_metres_by_band": [round(value) for value in band_metres]}
    if not stats["connected_schools"] or not output_edges:
        raise ValueError("No routable output")
    names = [f"{output.stem}_edges_{i}.json" for i in range(3)]
    encoded = pack_edges(output_edges)
    stride = 4 * math.ceil((len(encoded) / 4) / len(names))
    for part, name in enumerate(names):
        shard = {"schema": 1, "updated": date, "part": part, "edges_b64": encoded[part*stride:(part+1)*stride]}
        output.with_name(name).write_text(json.dumps(shard, separators=(",", ":"))+"\n", encoding="utf-8")
    result = dict(schema=1, updated=date, bbox=BBOX, bands=BANDS, places=places,
                  edge_encoding="delta-varint-v1", edges_files=names, stats=stats, method={
                      "source": "OpenStreetMap contributors / Geofabrik",
                      "network": "OSM ways joined only at shared nodes; use walkable highway classes, pedestrian access/direction and hard barriers where mapped.",
                      "distance": "Shortest route in metres from edge midpoint to a mapped school destination, including the school-to-network snap offset. Universities are reference points only.",
                      "destinations": "School entrances mapped near school area boundaries may be snapped within 18 m; otherwise representative points are snapped within 60 m. Estimated snaps may cross an unmapped barrier or miss a usable gate.",
                      "extent": "Destinations are limited to the Freetown study window; exterior network buffered roughly 2 km. A null is no route to a connected mapped school in this model.",
                      "limitations": "Not walking time or turn-by-turn directions. Does not measure slope, crossing safety, step-free access, school hours, enrollment or capacity. Missing roads, access tags, entrances or schools can affect results; conditional access is not evaluated."
                  })
    output.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":"))+"\n", encoding="utf-8")
    print(json.dumps(stats))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extract", type=Path)
    parser.add_argument("--schools", type=Path, default=Path("data/freetown_schools.json"))
    parser.add_argument("--output", type=Path, default=Path("data/freetown_school_access.json"))
    options = parser.parse_args()
    school_access(options.extract, options.schools, options.output)
