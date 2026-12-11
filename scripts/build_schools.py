#!/usr/bin/env python3
"""Generate independent, snapshot-backed Freetown school points from OpenStreetMap."""
import argparse
import json
import math
from pathlib import Path
import unicodedata

import osmium
from shapely.geometry import Point, shape

BBOX = (-13.31, 8.39, -13.15, 8.53)


def inside(x, y):
    w, s, e, n = BBOX
    return w <= x <= e and s <= y <= n


def norm(name):
    return " ".join(unicodedata.normalize("NFKC", name).casefold().split())


class Schools(osmium.SimpleHandler):
    factory = osmium.geom.GeoJSONFactory()

    def __init__(self):
        super().__init__()
        self.nodes = []
        self.areas = []

    def node(self, node):
        if node.tags.get("amenity") != "school" or not node.location.valid():
            return
        x, y = node.lon, node.lat
        if inside(x, y):
            self.nodes.append(("node", node.id, node.tags.get("name", ""), Point(x, y)))

    def area(self, area):
        if area.tags.get("amenity") != "school":
            return
        geometry = shape(json.loads(self.factory.create_multipolygon(area)))
        if geometry.is_empty:
            raise ValueError(f"School area has empty geometry: {area.orig_id()}")
        centre = geometry.representative_point()
        if inside(centre.x, centre.y):
            self.areas.append(("way" if area.from_way() else "relation",
                               area.orig_id(), area.tags.get("name", ""), centre, geometry))


def schools(path, output):
    with osmium.io.Reader(str(path)) as reader:
        date = reader.header().get("osmosis_replication_timestamp")
    if not date:
        raise ValueError("Extract has no source timestamp")
    handler = Schools()
    handler.apply_file(str(path), locations=True, idx="flex_mem")
    rows = [a[:4] for a in handler.areas]
    for node in handler.nodes:
        name = norm(node[2])
        # Merge a named point only when a containing school area has the same name.
        if name and any(norm(a[2]) == name and a[4].covers(node[3]) for a in handler.areas):
            continue
        rows.append(node)
    # OSM can tag multiple buildings on one campus with the same school name.
    # Group nearby exact name matches; keep unnamed or differently named records.
    visited = set()
    collapsed = []
    for i, row in enumerate(rows):
        if i in visited:
            continue
        visited.add(i)
        name = norm(row[2])
        group = [row]
        if name:
            for current in group:
                for j, candidate in enumerate(rows):
                    if j in visited or norm(candidate[2]) != name:
                        continue
                    dx = (current[3].x-candidate[3].x) * 111195 * math.cos(math.radians(8.46))
                    dy = (current[3].y-candidate[3].y) * 111195
                    if math.hypot(dx, dy) <= 175:
                        visited.add(j)
                        group.append(candidate)
        x = sum(f[3].x for f in group)/len(group)
        y = sum(f[3].y for f in group)/len(group)
        chosen = min(group, key=lambda f: ((f[3].x-x)**2+(f[3].y-y)**2, f[0], f[1]))
        collapsed.append((*chosen, len(group)))
    output_rows = [
        {"osm_type": k, "osm_id": i, "name": name, "amenity": "school",
         "lon": round(point.x, 7), "lat": round(point.y, 7), "merged": n}
        for k, i, name, point, n in sorted(collapsed, key=lambda a: (a[0], a[1]))
    ]
    if len(output_rows) < 25 or len({(p["osm_type"], p["osm_id"]) for p in output_rows}) != len(output_rows):
        raise ValueError("Unexpectedly small or duplicated school dataset")
    result = {"schema": 1, "updated": date, "bbox": BBOX, "source": "Geofabrik / OpenStreetMap contributors",
              "tag": "amenity=school", "method": "Area interior points and mapped nodes; merge matching named nodes contained in an area, and cluster matching normalized names linked within 175 m. Unnamed records remain separate. Not an official schools count.",
              "count": len(output_rows), "records_after_containment": len(rows), "points": output_rows}
    output.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":"))+"\n", encoding="utf-8")
    print(f'{len(output_rows)} mapped school features on {date}')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extract", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/freetown_schools.json"))
    args = parser.parse_args()
    schools(args.extract, args.output)
