#!/usr/bin/env python3
"""Aggregate verified annual sources for additional published boundary editions."""

import argparse
import json
from pathlib import Path
import shutil
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio import Affine

from constituency_data import ROOT, digest, integer_window, polygon_indices, zonal, independent_pixel_check


def samples(frame):
    eligible = frame.loc[~frame.status.str.startswith("excluded")]
    positions = sorted(set([eligible.index[0], eligible.index[len(eligible)//2], eligible.index[-1],
                            *eligible.area_km2.nsmallest(2).index, *eligible.area_km2.nlargest(2).index]))
    return positions


def annual_crop(item, cache, output, bounds):
    path = cache / item["folder"] / item["name"]
    algorithm = "sha256" if "sha256" in item else "md5"
    assert path.stat().st_size == item["bytes"] and digest(path, algorithm) == item[algorithm], path
    name = f"{item['series']}_{item['year']}_{item.get('satellite', '')}"
    crop = output / "crops" / f"{name}.tif"
    report = crop.with_suffix(".json")
    if report.exists() and crop.exists():
        info = json.loads(report.read_text())
        if (info["manifest_item"] == item and info["bounds"] == list(bounds)
                and info["code_sha256"] == digest(__file__) and info["crop_sha256"] == digest(crop)):
            with rasterio.open(crop) as src:
                return src.read(1, masked=True), src.transform, info
    temporary = None
    raster = path
    if path.suffix == ".zip":
        saved = cache / "chen-extracted" / f"{item['year']}.tif"
        with zipfile.ZipFile(path) as archive:
            members = [n for n in archive.namelist() if n.lower().endswith(".tif")]
            assert len(members) == 1
            if saved.exists():
                # The archive CRC establishes that the optional extracted copy is identical.
                import zlib
                crc = 0
                with saved.open("rb") as handle:
                    for chunk in iter(lambda: handle.read(8 << 20), b""):
                        crc = zlib.crc32(chunk, crc)
                assert crc == archive.getinfo(members[0]).CRC
                raster = saved
            else:
                temporary = output / "temporary" / f"{name}.tif"
                temporary.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(members[0]) as source, temporary.open("wb") as dest:
                    shutil.copyfileobj(source, dest, 8 << 20)
                raster = temporary
    with rasterio.open(raster) as src:
        assert src.crs.to_epsg() == 4326 and src.count == 1
        assert src.scales == (1.0,) and src.offsets == (0.0,)
        window = integer_window(bounds, src.transform, src.width, src.height)
        array = src.read(1, window=window, masked=True)
        transform = src.window_transform(window)
        crop.parent.mkdir(parents=True, exist_ok=True)
        profile = src.profile.copy()
        profile.update(driver="GTiff", width=array.shape[1], height=array.shape[0], transform=transform,
                       tiled=True, blockxsize=512, blockysize=512, compress="deflate")
        with rasterio.open(crop, "w", **profile) as dest:
            dest.write(array.filled(src.nodata if src.nodata is not None else 0), 1)
            dest.write_mask(~np.ma.getmaskarray(array))
    with rasterio.open(crop) as check:
        reread = check.read(1, masked=True)
        assert np.array_equal(np.ma.getmaskarray(array), np.ma.getmaskarray(reread))
        assert np.array_equal(array.compressed(), reread.compressed())
    if temporary is not None:
        assert temporary.resolve().is_relative_to((output / "temporary").resolve())
        temporary.unlink()
    info = {"manifest_item": item, "source_sha256": digest(path), "crop_sha256": digest(crop),
            "code_sha256": digest(__file__), "bounds": list(bounds), "shape": list(array.shape),
            "transform": list(transform)[:6]}
    report.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    return array, transform, info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--original-build", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--series", nargs="*")
    parser.add_argument("--years", type=int, nargs="*")
    args = parser.parse_args()
    registry = json.loads((args.geometry / "editions.json").read_text(encoding="utf-8"))
    entries = [e for e in registry["editions"] if e["available"] and not e.get("reuse_original_level")]
    frames = {e["id"]: gpd.read_parquet(args.geometry / e["prepared_file"]) for e in entries}
    hashes = {e["id"]: digest(args.geometry / e["prepared_file"]) for e in entries}
    assert hashes == {e["id"]: e["prepared_sha256"] for e in entries}
    # Match the original study extent so its independently verified observation masks can be reused.
    all_bounds = np.array([e["bounds"] for e in registry["editions"] if e["available"]])
    bounds = (all_bounds[:, 0].min(), all_bounds[:, 1].min(), all_bounds[:, 2].max(), all_bounds[:, 3].max())
    manifest = json.loads((ROOT / "data/remote-sensing/nightlights-boundaries/sources.json").read_text())
    grid, indices, independent_cache = None, {}, {}
    for item in manifest:
        if args.series and item["series"] not in args.series:
            continue
        if args.years and item["year"] not in args.years:
            continue
        name = f"{item['series']}_{item['year']}_{item.get('satellite', '')}"
        dest = args.output / "annual" / name
        audit_path = dest / "validation.json"
        if audit_path.exists():
            previous = json.loads(audit_path.read_text())
            if (previous["code_sha256"] == digest(__file__) and previous["boundary_sha256"] == hashes
                    and previous["manifest_item"] == item
                    and previous["shared_code_sha256"] == digest(ROOT / "scripts/constituency_data.py")
                    and all(digest(dest / f"{key}.parquet") == value for key, value in previous["panels_sha256"].items())):
                print(name, "already verified", flush=True)
                continue
        array, transform, source = annual_crop(item, args.cache, args.output, bounds)
        values = array.data
        valid = ~np.ma.getmaskarray(array) & np.isfinite(values) & (values >= 0)
        if item["series"] in ("dmsp", "dmsp_like"):
            valid &= values <= 63
        coverage = None
        if item["series"] == "viirs":
            baseline = json.loads((args.original_build / "annual" / name / "validation.json").read_text())
            coverage = baseline["observation_coverage"]
            assert coverage["applied"] and baseline["source_sha256"] == source["source_sha256"]
            mask = args.cache / "verified-coverage" / coverage["mask_file"]
            assert digest(mask) == coverage["mask_sha256"]
            with rasterio.open(mask) as ref:
                assert ref.shape == values.shape and np.allclose(tuple(ref.transform), tuple(transform), rtol=0, atol=1e-10)
                observed = ref.read(1).astype(bool)
            valid &= observed
        new_grid = (values.shape, tuple(transform))
        if new_grid != grid:
            indices, independent_cache = {}, {}
            for eid, frame in frames.items():
                indices[eid] = [idx.astype(np.int32) for idx in polygon_indices(frame, values.shape, transform)]
            grid = new_grid
        dest.mkdir(parents=True, exist_ok=True)
        audit = {"manifest_item": item, "source": source, "boundary_sha256": hashes,
                 "code_sha256": digest(__file__), "shared_code_sha256": digest(ROOT / "scripts/constituency_data.py"),
                 "observation_coverage": coverage, "independent_checks": {}, "panels_sha256": {}}
        for eid, frame in frames.items():
            idx = indices[eid]
            metrics = zonal(values, idx, valid, 7 if item["series"] in ("dmsp", "dmsp_like") else None)
            panel = pd.concat([frame.drop(columns="geometry").reset_index(drop=True), metrics], axis=1)
            panel["year"], panel["series"] = item["year"], item["series"]
            panel["source_status"], panel["source_file"] = item["source_status"], item["name"]
            panel["satellite"], panel["period"] = item.get("satellite", ""), item.get("period", str(item["year"]))
            if coverage:
                panel["pixels_without_observations"] = [int((~observed.ravel()[x]).sum()) for x in idx]
            path = dest / f"{eid}.parquet"
            panel.to_parquet(path, index=False)
            audit["panels_sha256"][eid] = digest(path)
            audit["independent_checks"][eid] = independent_pixel_check(values, valid, frame, idx, transform, samples(frame), independent_cache)
        audit_path.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
        print(name, len(frames), "editions verified", flush=True)


if __name__ == "__main__":
    main()
