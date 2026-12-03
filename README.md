# Sierra Leone Road Network · #31DayOSMChallenge

[Open the interactive map](https://dd-mak.github.io/slroads/).

Road network explorer for Sierra Leone using OpenStreetMap, MapLibre GL JS and GitHub Pages. Speed limits, street lighting, surface, track grade, railway overlay, English/Krio, dark mode and GeoJSON/CSV exports.

## Data pipeline

The monthly workflow downloads the seven road groups, validates their geometry, unique way IDs and counts, and calculates nationwide and per-class aggregates. A failed group or a count drop exceeding 20% aborts publication; inspect unexpected legitimate drops before changing the guard. Existing published files are preserved on download or validation failure.

| File | Contents |
|---|---|
| `data/meta.json` | Snapshot date, file lists, counts and dataset metadata |
| `data/roads_*.geojson` | Map geometry and normalized attributes |
| `data/stats.json` | Network composition and attribute distributions |
| `data/quality.json` | Eligible, tagged and usable way counts and lengths |
| `data/history.json` | One complete observation per UTC month, nationwide and by class |

Analytics files appear after the first successful upgraded build. Existing map file names and metadata fields are retained. The current frontend is unchanged.

## Methodology

Lengths are sums of mapped OSM way geometries (km), including paths and tracks where selected. Counts represent OSM ways, not unique named roads. Attribute coverage uses eligible road length or way count as denominator; track grade applies only to tracks. Tagged means a value exists; usable means the value is recognized by the explicit normalization rules. Unknown surfaces, nonnumeric speed limits and ambiguous lighting are not treated as known values. Numeric mph limits are converted to km/h. Coverage is not an assessment of real-world accuracy or physical network completeness. Historical changes may reflect mapping edits rather than construction. History starts with the first complete upgraded snapshot; no historical values are invented.

## Refresh data

Automatic: first day of each month at 03:00 UTC.
Manual: Actions → Update road data → Run workflow.
Local: `python -m unittest discover -s scripts -p 'test_*.py'` then `python scripts/build_data.py`.

## Deploy

Settings → Pages → Deploy from branch → main / root.

Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) (ODbL). Basemap © CARTO.

## Experimental Freetown Space Syntax

The independent **Update Freetown urban analysis** workflow runs on the eighth day of each month at 04:00 UTC, or manually. It uses Cityseer 5.8.0 and its OSM network preparation and angular segment centrality methods. The study window is an approximate bounding box (-13.31, 8.38, -13.15, 8.51), projected to UTM zone 28N (EPSG:32628) with an 800 m network-context buffer. Metrics use an 800 m network threshold and are published for segments whose midpoints lie inside the study window.

- Integration: Cityseer's Hillier angular closeness (`cc_hillier_800_ang`).
- Choice: angular betweenness (`cc_betweenness_800_ang`).
- Outputs: `data/freetown_syntax.geojson` and `data/freetown_syntax_meta.json` (actual values and quantiles, version, timestamp and geometry checksum).

These are experimental theoretical network indicators, not observed movement, and do not include terrain, population or traffic weights. The study boundary is not an official city boundary. Geometry and results require local validation. Segment IDs are snapshot-local. No frontend changes are included. The files appear only after a successful workflow.

Local: install `scripts/requirements-urban.txt`, run `python scripts/build_urban.py --smoke-test`, then `python scripts/build_urban.py`.

Reference: https://cityseer.benchmarkurbanism.com/guide/centrality/
