#!/usr/bin/env python3
"""Aggregate pinned source rasters directly to fixed district, AC and PC editions.

The manifest lists exact publisher files, their checksums and source status.
Source downloads and intermediate arrays stay in --cache. Results go to --output.
"""

import argparse
import json
from pathlib import Path
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

from constituency_data import (ROOT, digest, integer_window, polygon_indices, zonal,
                               independent_pixel_check, prepare_boundaries)


def source_path(path):
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".tif")]
        if len(names) != 1:
            raise ValueError(f"Expected one raster in {path}; found {names}")
        return "/vsizip/" + path.resolve().as_posix() + "/" + names[0]
    return str(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ac", type=Path, required=True, help="Susewind AC 2014 GeoParquet")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/ntl")
    parser.add_argument("--output", type=Path, default=ROOT / ".cache/boundary-nightlights")
    parser.add_argument("--series", nargs="*")
    parser.add_argument("--years", nargs="*", type=int)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    geometry_dir = args.output / "geometry"
    prepare_boundaries(args.ac, geometry_dir)
    frames = {level: gpd.read_parquet(geometry_dir / f"{level}_boundaries.parquet")
              for level in ("district", "ac", "pc")}
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    indices_cache = {}
    independent_cache = {}
    for item in manifest:
        if args.series and item["series"] not in args.series:
            continue
        if args.years and item["year"] not in args.years:
            continue
        name = f"{item['series']}_{item['year']}_{item.get('satellite', '')}"
        dest = args.output / "annual" / name
        if (dest / "validation.json").exists():
            previous = json.loads((dest / "validation.json").read_text())
            if (previous.get("manifest_item") == item and previous.get("code_sha256") == digest(__file__)
                    and previous.get("shared_code_sha256") == digest(ROOT / "scripts/constituency_data.py")
                    and previous.get("boundary_sha256") == {k: digest(geometry_dir / f"{k}_boundaries.parquet") for k in frames}):
                print(name, "already verified", flush=True)
                continue
        path = args.cache / item["folder"] / item["name"]
        algorithm = "sha256" if "sha256" in item else "md5"
        assert path.stat().st_size == item["bytes"] and digest(path, algorithm) == item[algorithm], path
        with rasterio.open(source_path(path)) as src:
            assert src.crs.to_epsg() == 4326 and src.count == 1
            assert src.scales == (1.0,) and src.offsets == (0.0,)
            # The margin includes all geometry bounds, including coastal islands.
            bounds = np.array([f.total_bounds for f in frames.values()])
            bbox = (bounds[:, 0].min(), bounds[:, 1].min(), bounds[:, 2].max(), bounds[:, 3].max())
            window = integer_window(bbox, src.transform, src.width, src.height)
            array = src.read(1, window=window, masked=True)
            transform = src.window_transform(window)
            values = array.data
            valid = ~np.ma.getmaskarray(array) & np.isfinite(values)
            if item["series"] in ("dmsp_like", "dmsp"):
                valid &= (values >= 0) & (values <= 63)
            else:
                valid &= values >= 0
            metadata = {"crs": str(src.crs), "transform": list(transform), "shape": list(values.shape),
                        "nodata": src.nodata, "min_valid": float(values[valid].min()),
                        "max_valid": float(values[valid].max())}
        grid = (values.shape, tuple(transform))
        if grid not in indices_cache:
            indices_cache[grid] = {level: polygon_indices(f, values.shape, transform) for level, f in frames.items()}
        dest.mkdir(parents=True, exist_ok=True)
        audit = {"manifest_item": item, "source_sha256": digest(path), "code_sha256": digest(__file__),
                 "shared_code_sha256": digest(ROOT / "scripts/constituency_data.py"),
                 "boundary_sha256": {k: digest(geometry_dir / f"{k}_boundaries.parquet") for k in frames},
                 "raster": metadata, "independent_checks": {}}
        for level, frame in frames.items():
            idx = indices_cache[grid][level]
            metrics = zonal(values, idx, valid, 7 if item["series"] in ("dmsp", "dmsp_like") else None)
            panel = pd.concat([frame.drop(columns="geometry").reset_index(drop=True), metrics], axis=1)
            panel["year"] = item["year"]
            panel["series"] = item["series"]
            panel["source_status"] = item["source_status"]
            panel["source_file"] = item["name"]
            panel["satellite"] = item.get("satellite", "")
            panel["period"] = item.get("period", str(item["year"]))
            panel.to_parquet(dest / f"{level}.parquet", index=False)
            # Geographic extremes, small urban polygons and a deterministic spread.
            sample = sorted(set([0, len(frame)//2, len(frame)-1,
                                 *frame.area_km2.nsmallest(2).index.tolist(),
                                 *frame.area_km2.nlargest(2).index.tolist()]))
            audit["independent_checks"][level] = independent_pixel_check(values, valid, frame, idx, transform, sample, independent_cache)
        (dest / "validation.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
        print(name, "verified", flush=True)


if __name__ == "__main__":
    main()
