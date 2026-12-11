#!/usr/bin/env python3
"""Build a validated nationwide OSM snapshot and compact analytics."""
import argparse
import json, math, os, sys, time, datetime, urllib.parse, urllib.request
import re, tempfile, hashlib, gzip
from pathlib import Path

OVP = ["https://overpass-api.de/api/interpreter",
       "https://overpass.kumi.systems/api/interpreter",
       "https://overpass.private.coffee/api/interpreter"]
AREA = "area(id:3600192777)->.a;"          # relation 192777 = Sierra Leone
# file name -> (tier, classes). Tier 1+2 load on page open, tier 3 (local roads) on demand.
GROUPS = {"roads_t1": (1, ["motorway", "trunk", "primary"]),
          "roads_t2": (2, ["secondary", "tertiary"]),
          "roads_unclassified": (3, ["unclassified"]), "roads_residential": (3, ["residential"]),
          "roads_track": (3, ["track"]), "roads_service": (3, ["service"]), "roads_path": (3, ["path"])}
EXTRA = {"path": ["path", "footway", "cycleway", "pedestrian", "steps", "bridleway"],
         "residential": ["residential", "living_street"], "unclassified": ["unclassified", "road"]}
HW = {"living_street": "residential", "road": "unclassified", "footway": "path", "cycleway": "path",
      "pedestrian": "path", "steps": "path", "bridleway": "path"}
PAVED = set("asphalt paved concrete paving_stones sett concrete:plates concrete:lanes bricks cobblestone chipseal metal".split())

def km(c):
    d = 0
    for (x1, y1), (x2, y2) in zip(c, c[1:]):
        p = math.pi / 180
        h = math.sin((y2 - y1) * p / 2) ** 2 + math.cos(y1 * p) * math.cos(y2 * p) * math.sin((x2 - x1) * p / 2) ** 2
        d += 12742 * math.asin(math.sqrt(min(1, h)))
    return round(d, 3)

UNPAVED = set("unpaved gravel fine_gravel compacted dirt earth ground sand mud grass grass_paver clay laterite pebblestone woodchips rock".split())

def num(v):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(km/h|kmh|kph|mph)?\s*", str(v), re.I)
    if not m:
        return None
    speed = float(m[1]) * (1.609344 if (m[2] or "").lower() == "mph" else 1)
    return round(speed) if 0 < speed <= 300 else None

def surface_class(v):
    return "paved" if v in PAVED else "unpaved" if v in UNPAVED else "unknown"

def feature(e, known):
    t = e.get("tags", {}); c = t.get("highway", "").replace("_link", ""); c = HW.get(c, c)
    if c not in known or "geometry" not in e: return None
    co = [[round(g["lon"], 5), round(g["lat"], 5)] for g in e["geometry"]]
    if len(co) < 2: return None
    su = t.get("surface", "")
    tt = t.get("tracktype", "")
    return {"type": "Feature", "geometry": {"type": "LineString", "coordinates": co}, "properties": {
        "id": e["id"], "cls": c, "hw": t.get("highway", ""),
        "tg": ("g" + tt[5:] if tt in {"grade1", "grade2", "grade3", "grade4", "grade5"} and c == "track" else "none" if c == "track" else "na"),
        "name": t.get("name", ""), "ref": t.get("ref", ""), "surface": su,
        "sc": surface_class(su),
        "speed": num(t.get("maxspeed")), "maxspeed_raw": t.get("maxspeed", ""),
        "lit_raw": t.get("lit", ""), "lit": t.get("lit") if t.get("lit") in {"yes", "no"} else "unk",
        "tracktype_raw": tt,
        "km": km(co)}}

def overpass(query, tries=3):
    last = None
    for i in range(tries):
        url = OVP[i % len(OVP)]
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": query}).encode(),
                                         headers={"User-Agent": "sierra-leone-roads/1.0 (31 Day OSM Challenge)"})
            j = json.load(urllib.request.urlopen(req, timeout=180))
            if j.get("remark"): raise RuntimeError(j["remark"])
            elements = j["elements"]
            if not isinstance(elements, list):
                raise ValueError("Invalid Overpass elements")
            return elements
        except Exception as ex:
            last = ex; print(f"  attempt {i+1}/{tries} failed at {url}: {ex}", file=sys.stderr, flush=True)
            if i + 1 < tries:
                time.sleep(10 * (2 ** i))
    raise last

def classes_query(classes, bbox=None):
    tags = "|".join(x for c in classes for x in ([c, c + "_link"] if c in ("motorway", "trunk", "primary", "secondary", "tertiary") else EXTRA.get(c, [c])))
    spatial = "(" + ",".join(f"{v:.6f}" for v in bbox) + ")" if bbox else ""
    return f'[out:json][timeout:120];{AREA}way["highway"~"^({tags})$"]{spatial}(area.a);out geom tags;'



# South, west, north, east. Deliberately wider than Sierra Leone; the
# administrative area filter excludes ways outside the country.
COUNTRY_BBOX = (6.0, -14.0, 10.5, -10.0)
LARGE_GROUPS = {"roads_unclassified", "roads_residential", "roads_track", "roads_path"}

def quarters(bbox):
    s, w, n, e = bbox
    y, x = (s + n) / 2, (w + e) / 2
    return [(s,w,y,x), (s,x,y,e), (y,w,n,x), (y,x,n,e)]

def checked_elements(elements):
    if not isinstance(elements, list):
        raise ValueError("Invalid response: expected element list")
    for e in elements:
        if (not isinstance(e, dict) or e.get("type") != "way"
                or not isinstance(e.get("id"), int)
                or not isinstance(e.get("tags"), dict)
                or not isinstance(e.get("geometry"), list)
                or len(e["geometry"]) < 2):
            raise ValueError("Invalid or incomplete way in Overpass response")
        for p in e["geometry"]:
            if not (-180 <= p["lon"] <= 180 and -90 <= p["lat"] <= 90):
                raise ValueError("Invalid Overpass coordinates")
    return elements

def checkpoint_query(query, cache):
    # Cache successful responses only, scoped to the UTC snapshot day and
    # exact query. Never use checkpoint files from a previous day.
    key = hashlib.sha256(query.encode()).hexdigest()
    path = cache / (key + ".json.gz")
    if path.exists():
        try:
            with gzip.open(path, "rt", encoding="utf-8") as fh:
                elements = checked_elements(json.load(fh))
            print(f"  checkpoint: {len(elements)} ways", flush=True)
            return elements
        except (OSError, EOFError, ValueError, KeyError, TypeError):
            path.unlink(missing_ok=True)
    elements = checked_elements(overpass(query))
    with tempfile.NamedTemporaryFile(dir=cache, delete=False) as fh:
        tmp = Path(fh.name)
    try:
        with gzip.open(tmp, "wt", encoding="utf-8") as fh:
            json.dump(elements, fh, separators=(",", ":"), allow_nan=False)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return elements

def download_group(name, classes, cache):
    ways = {}
    def merge(elements):
        for e in elements:
            prior = ways.get(e["id"])
            # out geom without an output bbox returns the entire way,
            # so overlapping tile responses should match. Do not silently
            # accept conflicting geometry or tags from inconsistent snapshots.
            if prior is not None and (prior["geometry"] != e["geometry"] or prior["tags"] != e["tags"]):
                raise ValueError(f"Conflicting versions of way {e['id']}; retry with fresh checkpoints")
            ways[e["id"]] = e

    def tile(bbox, depth=0):
        print(f"  spatial tile {bbox}", flush=True)
        try:
            elements = checkpoint_query(classes_query(classes, bbox), cache)
        except Exception:
            if depth >= 3:
                raise
            print("  splitting failed tile into four", flush=True)
            for child in quarters(bbox):
                tile(child, depth + 1)
            return
        merge(elements)

    if name not in LARGE_GROUPS:
        try:
            elements = checkpoint_query(classes_query(classes), cache)
        except Exception:
            print("  country query failed; switching to spatial tiles", flush=True)
        else:
            merge(elements)
            return list(ways.values())
    for bbox in quarters(COUNTRY_BBOX):
        tile(bbox)
    return list(ways.values())


# All distances are mapped way lengths, not estimates of physical road construction.
SCHEMA = 1
FIELDS = ("surface", "speed", "lighting", "name_ref", "track_grade")

def bucket():
    return {"ways": 0, "km": 0.0}

def add(b, p):
    b["ways"] += 1
    b["km"] += p["km"]

def profile():
    return {"total": bucket(), "surface": {}, "speed": {}, "lighting": {},
            "track_grade": {}, "coverage": {k: {"eligible": bucket(), "tagged": bucket(),
                                               "usable": bucket()} for k in FIELDS}}

def record(a, p):
    add(a["total"], p)
    speed = p["speed"]
    band = "unknown" if speed is None else "le30" if speed <= 30 else "31_50" if speed <= 50 else "51_70" if speed <= 70 else "gt70"
    for key, value in (("surface", p["sc"]), ("speed", band), ("lighting", p["lit"]),
                       ("track_grade", p["tg"])):
        if key != "track_grade" or p["cls"] == "track":
            add(a[key].setdefault(value, bucket()), p)
    for key, tagged, usable in (
        ("surface", bool(p["surface"]), p["sc"] != "unknown"),
        ("speed", bool(p["maxspeed_raw"]), speed is not None),
        ("lighting", bool(p["lit_raw"]), p["lit"] in ("yes", "no")),
        ("name_ref", bool(p["name"] or p["ref"]), bool(p["name"] or p["ref"])),
        ("track_grade", bool(p["tracktype_raw"]), p["tg"] in {"g1","g2","g3","g4","g5"}),
    ):
        if key == "track_grade" and p["cls"] != "track":
            continue
        c = a["coverage"][key]
        add(c["eligible"], p)
        if tagged:
            add(c["tagged"], p)
        if usable:
            add(c["usable"], p)

def rounded(obj):
    if isinstance(obj, dict):
        return {k: rounded(v) for k, v in obj.items()}
    if isinstance(obj, float):
        return round(obj, 3)
    return obj

def read_json(path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))

def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")

def validate_features(feats, name, previous_count):
    if not feats:
        raise ValueError(f"{name}: empty snapshot")
    if previous_count and len(feats) < previous_count * 0.8:
        raise ValueError(f"{name}: way count fell more than 20%; inspect source before publishing")
    for f in feats:
        p = f["properties"]
        if not math.isfinite(p["km"]) or p["km"] < 0:
            raise ValueError(f"{name}: invalid length")
        for x, y in f["geometry"]["coordinates"]:
            if not (-180 <= x <= 180 and -90 <= y <= 90):
                raise ValueError(f"{name}: invalid coordinate")

def pbf_snapshot(path):
    """Read a single point-in-time extract, classifying each supported way once."""
    import osmium
    group_by_class = {cls: name for name, (_, classes) in GROUPS.items() for cls in classes}
    groups = {name: [] for name in GROUPS}

    class Reader(osmium.SimpleHandler):
        def way(self, way):
            highway = way.tags.get("highway", "")
            cls = HW.get(highway.removesuffix("_link"), highway.removesuffix("_link"))
            name = group_by_class.get(cls)
            if name is None:
                return
            if len(way.nodes) < 2 or not all(n.location.valid() for n in way.nodes):
                raise ValueError(f"Incomplete geometry for supported OSM way {way.id}")
            tags = {k: way.tags.get(k, "") for k in
                    ("highway", "name", "ref", "surface", "maxspeed", "lit", "tracktype")}
            row = {"id": way.id, "tags": tags,
                   "geometry": [{"lon": n.lon, "lat": n.lat} for n in way.nodes]}
            f = feature(row, {cls})
            if f is None:
                raise ValueError(f"Unsupported geometry for road {way.id}")
            groups[name].append(f)

    with osmium.io.Reader(str(path)) as reader:
        timestamp = reader.header().get("osmosis_replication_timestamp")
    if not timestamp:
        raise ValueError("OSM extract has no source timestamp")
    asof = datetime.datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    if not asof.tzinfo:
        raise ValueError("OSM extract's source timestamp has no timezone")
    with path.open("rb") as fp:
        digest = hashlib.file_digest(fp, "sha256").hexdigest()
    Reader().apply_file(str(path), locations=True, idx="flex_mem")
    source = {"method": "geofabrik-pbf-v1", "provider": "Geofabrik",
              "osm_attribution": "© OpenStreetMap contributors (ODbL)",
              "url": "https://download.geofabrik.de/africa/sierra-leone/index.html",
              "timestamp": asof.isoformat(), "sha256": digest}
    return groups, source


def main(out_dir="data", pbf=None):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.datetime.now(datetime.timezone.utc)
    pbf_groups, source = pbf_snapshot(Path(pbf)) if pbf else (None, {"method": "overpass-live-v1"})
    day = source["timestamp"][:10] if pbf else now.date().isoformat()
    if day > now.date().isoformat():
        raise ValueError("Input data timestamp is in the future")
    cache = Path(os.environ.get("SLROADS_CHECKPOINT_DIR", str(out.parent / ".slroads-checkpoints"))) / day
    cache.mkdir(parents=True, exist_ok=True)
    previous = read_json(out / "meta.json", {}) or {}
    if previous.get("updated", "")[:10] > day:
        raise ValueError("Refusing to replace the snapshot with older data")
    history = read_json(out / "history.json", {"schema": SCHEMA, "months": []})
    if history.get("schema") != SCHEMA or not isinstance(history.get("months"), list):
        raise ValueError("Unsupported history schema")
    meta = {"updated": day, "files": {"1": [], "2": [], "3": []}, "counts": {},
            "schema": SCHEMA, "complete": True, "datasets": {}, "source": source}
    national = profile()
    classes = {c: profile() for _, cs in GROUPS.values() for c in cs}
    seen = set()
    # Stage the entire snapshot. Any failed group aborts before replacing published files.
    with tempfile.TemporaryDirectory(prefix=".slroads-", dir=out) as tmp:
        stage = Path(tmp)
        for name, (tier, cs) in GROUPS.items():
            print(name, flush=True)
            if pbf_groups is not None:
                feats = pbf_groups.pop(name)
            else:
                feats = []
                for e in download_group(name, cs, cache):
                    f = feature(e, set(cs))
                    if f is None:
                        raise ValueError(f"{name}: invalid or unexpected way {e.get('id')}")
                    feats.append(f)
            for f in feats:
                way = f["properties"]["id"]
                if way in seen:
                    raise ValueError(f"Duplicate OSM way {way}")
                seen.add(way)
            filename = name + ".geojson"
            count = previous.get("counts", {}).get(name)
            if count is None and (out / filename).exists():
                count = len(read_json(out / filename)["features"])
            validate_features(feats, name, count)
            feats.sort(key=lambda f: f["properties"]["id"])
            with (stage / filename).open("w", encoding="utf-8") as fh:
                fh.write('{"type":"FeatureCollection","features":[\n' +
                         ",\n".join(json.dumps(f, separators=(",", ":"), ensure_ascii=False, allow_nan=False) for f in feats) + "\n]}\n")
            for f in feats:
                p = f["properties"]
                record(national, p)
                record(classes[p["cls"]], p)
            meta["counts"][name] = len(feats)
            meta["files"][str(tier)].append(filename)
            meta["datasets"][name] = {"updated": day, "ways": len(feats),
                                      "bytes": (stage / filename).stat().st_size}
            print(f"  {len(feats)} ways", flush=True)
            if not pbf:
                time.sleep(10)
        stats = rounded({"schema": SCHEMA, "updated": day, "complete": True,
                         "source": source, "national": national, "classes": classes})
        def quality(p):
            return p["coverage"]
        write_json(stage / "stats.json", stats)
        write_json(stage / "quality.json", {"schema": SCHEMA, "updated": day, "complete": True,
                   "national": quality(stats["national"]),
                   "classes": {k: quality(v) for k,v in stats["classes"].items()}})
        # Keep one fully validated observation per UTC month; reruns replace that month.
        month = day[:7]
        # Do not stitch observations from different selection methods into one trend.
        if history.get("method", "overpass-live-v1") != source["method"] and history["months"]:
            print("Starting a new comparable history baseline for", source["method"], flush=True)
            write_json(stage / ("history-" + history.get("method", "overpass-live-v1") + ".json"), history)
            history = {"schema": SCHEMA, "months": []}
        entries = {x["month"]: x for x in history["months"]}
        entries[month] = {"month": month, "updated": day, "national": stats["national"],
                          "classes": stats["classes"]}
        write_json(stage / "history.json", {"schema": SCHEMA,
                   "method": source["method"], "months": [entries[k] for k in sorted(entries)]})
        write_json(stage / "meta.json", meta)
        for path in sorted(stage.iterdir(), key=lambda p: p.name == "meta.json"):
            os.replace(path, out / path.name)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pbf", type=Path, help="A validated Geofabrik Sierra Leone .osm.pbf")
    parser.add_argument("--out-dir", default="data")
    args = parser.parse_args()
    main(args.out_dir, args.pbf)
