#!/usr/bin/env python3
"""Download public Earth Engine exports, verify tiles and assemble native-grid monthly rasters."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import subprocess
import zipfile

import numpy as np
import rasterio
from rasterio import Affine
from rasterio.windows import Window

from constituency_data import ROOT, digest


def fetch(job, output):
    name = f"{job['month']}_{job['row']}_{job['col']}.zip"
    path = output / "tiles" / name
    if not path.exists():
        partial = path.with_suffix(".part")
        subprocess.run(["curl.exe", "--fail", "--silent", "--show-error", "--location",
                        "--retry", "5", "--retry-all-errors", "--max-time", "240",
                        "--output", str(partial), job["url"]], check=True)
        partial.replace(path)
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None, path
        names = [n for n in archive.namelist() if n.endswith(".tif")]
        assert len(names) == 1, names
    uri = "/vsizip/" + path.resolve().as_posix() + "/" + names[0]
    with rasterio.open(uri) as src:
        assert src.crs.to_epsg() == 4326 and src.count == 2
        assert (src.width, src.height) == (job["width"], job["height"])
        assert np.allclose(tuple(src.transform)[:6], job["transform"], rtol=0, atol=1e-10)
        assert src.dtypes == ("float32", "float32"), src.dtypes
        assert src.descriptions in ((None, None), ("avg_rad", "cf_cvg")), src.descriptions
        array = src.read()
        cf = array[1]
        assert np.all((cf == -9999) | ((cf >= 0) & (cf == np.floor(cf))))
        assert np.isfinite(array[0][cf > 0]).all()
    return {**{k: v for k, v in job.items() if k != "url"}, "file": "tiles/" + name,
            "bytes": path.stat().st_size, "sha256": digest(path), "member": names[0], "zip_crc_passed": True}


def assemble(month, records, output):
    ordered = sorted(records, key=lambda r: (r["row"], r["col"]))
    assert len({(r['row'], r['col']) for r in ordered}) == len(ordered)
    first = ordered[0]
    assert first["row"] == first["col"] == 0
    width = max(r["col"] + r["width"] for r in ordered)
    height = max(r["row"] + r["height"] for r in ordered)
    transform = Affine(*first["transform"])
    filled = np.zeros((height, width), dtype=np.uint8)
    target = output / f"{month}.tif"
    profile = dict(driver="GTiff", width=width, height=height, count=2, dtype="float32",
                   crs="EPSG:4326", transform=transform, nodata=-9999, tiled=True,
                   compress="deflate", predictor=3, BIGTIFF="IF_SAFER")
    with rasterio.open(target, "w", **profile) as dest:
        dest.descriptions = ("avg_rad", "cf_cvg")
        for record in ordered:
            window = Window(record["col"], record["row"], record["width"], record["height"])
            assert np.allclose(tuple(dest.window_transform(window))[:6], record["transform"], rtol=0, atol=1e-10)
            uri = "/vsizip/" + (output / record["file"]).resolve().as_posix() + "/" + record["member"]
            with rasterio.open(uri) as source:
                dest.write(source.read(), window=window)
            filled[window.toslices()] += 1
    assert (filled == 1).all(), "Tiles must cover the study grid exactly once"
    checked = negative = no_observation = 0
    with rasterio.open(target) as dest:
        for record in ordered:
            window = Window(record["col"], record["row"], record["width"], record["height"])
            uri = "/vsizip/" + (output / record["file"]).resolve().as_posix() + "/" + record["member"]
            with rasterio.open(uri) as source:
                source_values, copied = source.read(), dest.read(window=window)
            assert np.array_equal(source_values.view("uint32"), copied.view("uint32"))
            checked += copied.shape[1] * copied.shape[2]
            negative += int(((copied[0] < 0) & (copied[1] > 0)).sum())
            no_observation += int((copied[1] <= 0).sum())
    return {"month": month, "file": target.name, "sha256": digest(target), "bytes": target.stat().st_size,
            "asset": first["asset"], "source_version": first["source_version"],
            "time_start": first["time_start"], "time_end": first["time_end"],
            "transform": list(transform)[:6], "shape": [height, width], "bands": ["avg_rad", "cf_cvg"],
            "compared_pixel_pairs": checked, "differing_pixel_bits": 0, "negative_observed_pixels": negative,
            "pixels_without_observations": no_observation, "tiles": ordered}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True, help="Temporary public export URL manifest; never publish it")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    (args.output / "tiles").mkdir(parents=True, exist_ok=True)
    jobs = [feature["properties"] for feature in json.loads(args.manifest.read_text())["features"]]
    assert all(j["asset"].startswith("NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG/2026") for j in jobs)
    records = []
    with ThreadPoolExecutor(max_workers=4) as executor:
        for task in as_completed([executor.submit(fetch, job, args.output) for job in jobs]):
            records.append(task.result())
            if len(records) % 8 == 0:
                print(f"Verified {len(records)}/{len(jobs)} tiles", flush=True)
    months = []
    for month in sorted({r["month"] for r in records}):
        months.append(assemble(month, [r for r in records if r["month"] == month], args.output))
        print(month, "assembled and compared bit-for-bit", flush=True)
    report = {"code_sha256": digest(__file__), "export_code_sha256": digest(ROOT / "scripts/export-viirs-monthly-2026.js"),
              "collection": "NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG", "months": months,
              "checked_on": "2026-11-28", "resampling": "none", "bands": ["avg_rad", "cf_cvg"]}
    (args.output / "earthengine-monthly-verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
