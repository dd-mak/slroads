#!/usr/bin/env python3
"""Experimental Freetown angular centrality, using Cityseer 5.8.0."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import tempfile
from importlib.metadata import version

import geopandas as gpd
import numpy as np
from shapely.geometry import box
from cityseer import CityNetwork

RADIUS = 800
CRS = 32628
# Approximate Freetown study window, not an administrative boundary.
BOUNDS = (-13.31, 8.38, -13.15, 8.51)
METRICS = {
    "integration": "cc_hillier_800_ang",
    "choice": "cc_betweenness_800_ang",
}

def study_area():
    return gpd.GeoSeries([box(*BOUNDS)], crs=4326).to_crs(CRS).iloc[0]

def prepare_results(cn, area):
    cn.centrality_simplest(
        distances=[RADIUS],
        closeness={"density": "1", "farness": "1 + c / 90"},
        betweenness={"betweenness": "1"},
        postprocess={"hillier": "density**2 / farness"},
    )
    result = cn.to_geopandas()
    if result.crs is None:
        raise ValueError("Missing result CRS")
    result = result.to_crs(CRS)
    result = result[result.geometry.interpolate(0.5, normalized=True).within(area)].copy()
    if result.empty or not result.geometry.geom_type.eq("LineString").all():
        raise ValueError("Expected nonempty street segment LineStrings")
    for name, col in METRICS.items():
        if col not in result:
            raise ValueError(f"Missing Cityseer metric: {col}; available columns: {list(result.columns)}")
        result[name] = result[col].astype(float)
        result.loc[~np.isfinite(result[name]) | (result[name] < 0), name] = np.nan
        if not result[name].notna().any():
            raise ValueError(f"No valid values for {name}")
    result = result.reset_index(drop=True)
    result["segment_id"] = result.index + 1
    result["length_m"] = result.geometry.length.round(2)
    result = result[["segment_id", "length_m", *METRICS, "geometry"]]
    return result

def publish(result, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    geo = json.loads(result.to_crs(4326).to_json(drop_id=True, na="null"))
    raw = json.dumps(geo, separators=(",", ":"), allow_nan=False).encode()
    stats = {}
    for key in METRICS:
        values = result[key].dropna()
        stats[key] = {"valid": int(values.size), "missing": int(result[key].isna().sum()),
                      "min": float(values.min()), "max": float(values.max()),
                      "quantiles": [float(x) for x in values.quantile([0,.2,.4,.6,.8,1])]}
    meta = {"schema": 1, "updated": dt.datetime.now(dt.timezone.utc).isoformat(),
            "experimental": True, "source": "OpenStreetMap contributors",
            "cityseer_version": version("cityseer"), "radius_m": RADIUS,
            "buffer_m": RADIUS, "study_bbox": BOUNDS, "analysis_crs": CRS,
            "segments": len(result), "metrics": stats, "metric_columns": METRICS,
            "geometry_sha256": hashlib.sha256(raw).hexdigest(),
            "limitations": "Approximate study window; theoretical angular centrality, not observed movement. No terrain, traffic or population weighting."}
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        stage = Path(tmp)
        (stage / "freetown_syntax.geojson").write_bytes(raw)
        (stage / "freetown_syntax_meta.json").write_text(json.dumps(meta, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        for name in ("freetown_syntax.geojson", "freetown_syntax_meta.json"):
            os.replace(stage / name, output / name)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data")
    parser.add_argument("--smoke-test", action="store_true")
    args = parser.parse_args()
    area = study_area()
    if args.smoke_test:
        from shapely.geometry import LineString
        # Offline test of the pinned API and metric export on a small connected grid.
        x, y = 480000, 940000
        lines = [LineString([(x+i*100,y+j*100),(x+(i+1)*100,y+j*100)])
                 for i in range(4) for j in range(5)]
        lines += [LineString([(x+i*100,y+j*100),(x+i*100,y+(j+1)*100)])
                  for i in range(5) for j in range(4)]
        gdf = gpd.GeoDataFrame(geometry=lines, crs=CRS)
        cn = CityNetwork.from_geopandas(gdf, crs=CRS)
        result = prepare_results(cn, box(x-1,y-1,x+401,y+401))
        with tempfile.TemporaryDirectory() as tmp:
            publish(result, tmp)
        print("Offline smoke test passed")
        return
    buffered = gpd.GeoSeries([area.buffer(RADIUS)], crs=CRS).to_crs(4326).iloc[0]
    cn = CityNetwork.from_osm(buffered, to_crs_code=CRS)
    # Keep buffer origins in the calculation so choice includes through-routes.
    # Only publish segments whose midpoints are inside the study window.
    result = prepare_results(cn, area)
    if len(result) < 100:
        raise ValueError("Suspiciously small Freetown network")
    publish(result, args.output)

if __name__ == "__main__":
    main()
