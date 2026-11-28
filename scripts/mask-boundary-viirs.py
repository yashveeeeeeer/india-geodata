#!/usr/bin/env python3
"""Rebuild native VIIRS aggregates with verified cloud-free observation masks."""

import argparse
import json
from pathlib import Path
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window

from constituency_data import ROOT, digest, polygon_indices, zonal, independent_pixel_check


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-build", type=Path, required=True, help="Unmodified native VIIRS build")
    parser.add_argument("--build", type=Path, default=ROOT / ".cache/boundary-nightlights")
    parser.add_argument("--reports", type=Path, nargs="+", required=True)
    parser.add_argument("--originals", type=Path, required=True, help="Directory containing the 2012 EOG coverage archive")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/ntl")
    parser.add_argument("--years", type=int, nargs="+", help="Build a subset; packaging still requires all years")
    args = parser.parse_args()
    reports = [(p, json.loads(p.read_text())) for p in args.reports]
    checks = {}
    for path, report in reports:
        for check in report["checks"]:
            assert check["year"] not in checks
            assert check["differing_pixel_bits"] == 0
            checks[check["year"]] = (check, path)
    expected = {i["year"] for i in json.loads((ROOT / "data/remote-sensing/nightlights-boundaries/sources.json").read_text()) if i["series"] == "viirs"}
    if args.years:
        assert set(args.years) <= expected
        expected = set(args.years)
        checks = {y: value for y, value in checks.items() if y in expected}
    assert set(checks) == expected, "Source verification must cover every native VIIRS year"
    frames = {k: gpd.read_parquet(args.build / "geometry" / f"{k}_boundaries.parquet") for k in ("district", "ac", "pc")}
    boundary_hashes = {k: digest(args.build / "geometry" / f"{k}_boundaries.parquet") for k in frames}
    for _, report in reports:
        assert report["boundary_sha256"] == boundary_hashes
    masks = args.cache / "verified-coverage"
    masks.mkdir(parents=True, exist_ok=True)
    index_cache, independent_cache = {}, {}
    for year in sorted(checks):
        reference, report_path = checks[year]
        base = args.base_build / "annual" / f"viirs_{year}_"
        audit_path = base / "validation.json"
        audit = json.loads(audit_path.read_text())
        target = args.build / "annual" / f"viirs_{year}_"
        if (target / "validation.json").exists():
            previous = json.loads((target / "validation.json").read_text()).get("observation_coverage", {})
            if (previous.get("code_sha256") == digest(__file__)
                    and previous.get("report_sha256") == digest(report_path)
                    and previous.get("base_validation_sha256") == digest(audit_path)
                    and all(previous.get("panels_sha256", {}).get(k) == digest(target / f"{k}.parquet") for k in frames)):
                print(year, "coverage already applied and verified", flush=True)
                continue
        assert "observation_coverage" not in audit, "Use an unchanged preliminary build"
        assert audit["code_sha256"] == digest(ROOT / "scripts/build-boundary-nightlights.py")
        assert audit["shared_code_sha256"] == digest(ROOT / "scripts/constituency_data.py")
        assert audit["boundary_sha256"] == boundary_hashes
        item = audit["manifest_item"]
        mirror = args.cache / item["folder"] / item["name"]
        assert digest(mirror) == reference["mirror_sha256"] == item["sha256"]
        shape = tuple(audit["raster"]["shape"])
        transform = rasterio.Affine(*audit["raster"]["transform"][:6])
        observed = np.zeros(shape, dtype=bool)
        if reference["reference_kind"] == "earth_engine":
            filled = np.zeros(shape, dtype=np.uint8)
            for tile in reference["tiles"]:
                path = args.cache / "earthengine-verification" / tile["file"]
                assert digest(path) == tile["sha256"]
                with zipfile.ZipFile(path) as archive:
                    inner = next(n for n in archive.namelist() if n.endswith(".tif"))
                with rasterio.open("/vsizip/" + path.resolve().as_posix() + "/" + inner) as src:
                    coverage = src.read(2, masked=True)
                rows = slice(tile["row"], tile["row"]+tile["height"])
                cols = slice(tile["col"], tile["col"]+tile["width"])
                observed[rows, cols] = ~np.ma.getmaskarray(coverage) & np.isfinite(coverage.data) & (coverage.data > 0)
                filled[rows, cols] += 1
            assert (filled == 1).all()
        else:
            info = reference["coverage_file"]
            path = args.originals / info["name"]
            assert digest(path) == info["sha256"]
            with rasterio.open("/vsigzip/" + path.resolve().as_posix()) as src:
                c0, r0 = (~src.transform) * (transform.c, transform.f)
                window = Window(int(round(c0)), int(round(r0)), shape[1], shape[0])
                assert np.allclose(list(src.window_transform(window))[:6], list(transform)[:6], atol=1e-10, rtol=0)
                coverage = src.read(1, window=window, masked=True)
                observed = ~np.ma.getmaskarray(coverage) & np.isfinite(coverage.data) & (coverage.data > 0)
        mask_path = masks / f"{year}.tif"
        with rasterio.open(mask_path, "w", driver="GTiff", height=shape[0], width=shape[1], count=1,
                           dtype="uint8", crs="EPSG:4326", transform=transform, compress="DEFLATE", tiled=True) as dst:
            dst.write(observed.astype(np.uint8), 1)
        with rasterio.open(mirror) as src:
            c0, r0 = (~src.transform) * (transform.c, transform.f)
            window = Window(int(round(c0)), int(round(r0)), shape[1], shape[0])
            values = src.read(1, window=window, masked=True)
        valid = ~np.ma.getmaskarray(values) & np.isfinite(values.data) & (values.data >= 0) & observed
        unobserved_flat = ~observed.ravel()
        target = args.build / "annual" / f"viirs_{year}_"
        target.mkdir(parents=True, exist_ok=True)
        coverage_counts = {}
        for level, frame in frames.items():
            key = (level, shape, tuple(transform))
            if key not in index_cache:
                index_cache[key] = polygon_indices(frame, shape, transform)
            indices = index_cache[key]
            panel = pd.read_parquet(base / f"{level}.parquet")
            metrics = zonal(values.data, indices, valid)
            for column in metrics:
                panel[column] = metrics[column]
            panel["pixels_without_observations"] = [int(unobserved_flat[idx].sum()) for idx in indices]
            expected_counts = {r["region_id"]: r["pixels_without_observations"] for r in reference["regions_with_no_observation_pixels"][level]}
            assert panel.pixels_without_observations.tolist() == [expected_counts.get(r, 0) for r in panel.region_id]
            assert (panel.valid_pixels <= panel.grid_pixels-panel.pixels_without_observations).all()
            positions = [frame.index[frame.region_id == c["region_id"]].item() for c in audit["independent_checks"][level]]
            audit["independent_checks"][level] = independent_pixel_check(values.data, valid, frame, indices, transform, positions, independent_cache)
            panel.to_parquet(target / f"{level}.parquet", index=False)
            coverage_counts[level] = int(panel.pixels_without_observations.sum())
        audit["observation_coverage"] = {"applied": True, "rule": "cf_cvg > 0, finite and unmasked",
             "mask_file": mask_path.name, "mask_sha256": digest(mask_path),
             "reference_kind": reference["reference_kind"], "report_sha256": digest(report_path),
             "code_sha256": digest(__file__), "base_validation_sha256": digest(audit_path),
             "panels_sha256": {k: digest(target / f"{k}.parquet") for k in frames},
             "pixels_without_observations_by_geography": coverage_counts}
        (target / "validation.json").write_text(json.dumps(audit, indent=2)+"\n", encoding="utf-8")
        print(year, "coverage applied and independent region sums checked", flush=True)


if __name__ == "__main__":
    main()
