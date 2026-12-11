# Sierra Leone Road Network · #31DayOSMChallenge

[Open the interactive map](https://dd-mak.github.io/slroads/) · Field guide: [English](https://dd-mak.github.io/slroads/about.html) · [Krio](https://dd-mak.github.io/slroads/about-kri.html).

Road network explorer for Sierra Leone using OpenStreetMap, MapLibre GL JS and GitHub Pages. Speed limits, street lighting, surface, track grade, railway overlay, English/Krio, dark mode and GeoJSON/CSV exports.

## Data pipeline

The monthly workflow downloads a single [Geofabrik Sierra Leone OpenStreetMap extract](https://download.geofabrik.de/africa/sierra-leone/index.html), checks its checksum, then builds seven road groups. It validates geometry, unique way IDs and counts, and calculates nationwide and per-class aggregates. The map and reports use the extract’s source date, not the build date. A failed group or a count drop exceeding 20% aborts publication; inspect unexpected legitimate drops before changing the guard. Existing published files are preserved on download or validation failure.

| File | Contents |
|---|---|
| `data/meta.json` | Snapshot date, file lists, counts and dataset metadata |
| `data/roads_*.geojson` | Map geometry and normalized attributes |
| `data/stats.json` | Network composition and attribute distributions |
| `data/quality.json` | Eligible, tagged and usable way counts and lengths |
| `data/history.json` | One complete observation per UTC month, nationwide and by class |

The Geofabrik extract is a snapshot boundary, not a legal boundary; some cross-border ways may extend beyond it. History uses comparable snapshots from the same extraction method. One observation is a baseline, not a trend.

## Methodology

Lengths are sums of mapped OSM way geometries (km), including paths and tracks where selected. Counts represent OSM ways, not unique named roads. Attribute coverage uses eligible road length or way count as denominator; track grade applies only to tracks. Tagged means a value exists; usable means the value is recognized by the explicit normalization rules. Unknown surfaces, nonnumeric speed limits and ambiguous lighting are not treated as known values. Numeric mph limits are converted to km/h. Coverage is not an assessment of real-world accuracy or physical network completeness. Historical changes may reflect mapping edits rather than construction. History starts with the first complete upgraded snapshot; no historical values are invented.

## Refresh data

Automatic: first day of each month at 03:00 UTC.
Manual: Actions → Update road data → Run workflow.
Local: install `osmium==4.3.0`, download and verify the Geofabrik Sierra Leone PBF, run `python -m unittest discover -s scripts -p 'test_*.py'`, then `python scripts/build_data.py --pbf /path/to/sierra-leone.osm.pbf`.

In the **Freetown** tab, choose **Show study circle** to measure selected road length inside a movable circle. Its radius is straight-line; it measures the roads currently loaded and selected, not walking access or the physical network’s completeness. Run `node --test test-study-area.cjs` for circle geometry tests.

## Deploy

Settings → Pages → Deploy from branch → main / root.

Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) (ODbL). Basemap © CARTO, with an OpenStreetMap raster basemap in the Leaflet fallback when WebGL is unavailable.

## Experimental Freetown Space Syntax

The independent **Update Freetown urban analysis** workflow runs on the eighth day of each month at 04:00 UTC, or manually. It uses Cityseer 5.8.0 and its OSM network preparation and angular segment centrality methods. The study window is an approximate bounding box (-13.31, 8.38, -13.15, 8.51), projected to UTM zone 28N (EPSG:32628) with an 800 m network-context buffer. Metrics use an 800 m network threshold and are published for segments whose midpoints lie inside the study window.

- Integration: Cityseer's Hillier angular closeness (`cc_hillier_800_ang`).
- Choice: angular betweenness (`cc_betweenness_800_ang`).
- Outputs: `data/freetown_syntax.geojson` and `data/freetown_syntax_meta.json` (actual values and quantiles, version, timestamp and geometry checksum).

These are experimental theoretical network indicators, not observed movement, and do not include terrain, population or traffic weights. The study boundary is not an official city boundary. Geometry and results require local validation. Segment IDs are snapshot-local. No frontend changes are included. The files appear only after a successful workflow.

Local: install `scripts/requirements-urban.txt`, run `python scripts/build_urban.py --smoke-test`, then `python scripts/build_urban.py`.

Reference: https://cityseer.benchmarkurbanism.com/guide/centrality/

The About field guide is published as two static HTML editions. Edit the text in `scripts/build_about.py` and regenerate both with `python scripts/build_about.py`.

**Freetown → School density** reads the bundled `data/freetown_schools.json` without Overpass. The national refresh recreates it with `python scripts/build_schools.py /path/to/extract.osm.pbf`. It counts OSM school records after grouping nearby matching names, not registered schools or educational access.

### Freetown: walking to schools

Enable **Walk to schools** to colour mapped pedestrian segments by shortest modeled walking distance to a connected school. Optional school and university markers start off. Universities are not routing destinations. The round selector still measures roads; in this mode, it also shows the pedestrian-network length within 800 m walking distance and the education places inside the circle. The study circle is an area filter, not a walking catchment.

The saved OSM network, source date, education markers and method notes are described by `data/freetown_school_access.json`. Three same-date compact sidecars load only when walking access is enabled. Values are midpoint estimates; a disconnected segment can reflect incomplete mapping. Route access is not a claim about grade, safety, capacity, hours or step-free access.
