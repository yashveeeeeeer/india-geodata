#!/usr/bin/env python3
"""Download independent Earth Engine pixels and compare every study-grid pixel."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time
import urllib.error
import urllib.request
import zipfile

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.windows import Window
import truststore

from constituency_data import ROOT, digest, polygon_indices


def fetch(job, directory):
    path = directory / f"{job['year']}_{job['row']}_{job['col']}.zip"
    if not path.exists():
        partial = path.with_suffix(".part")
        request = urllib.request.Request(job["url"], headers={"User-Agent": "india-geodata-source-verification/1.0"})
        for attempt in range(5):
            try:
                with urllib.request.urlopen(request, timeout=180) as response, partial.open("wb") as out:
                    if response.status != 200:
                        raise ValueError(f"Download returned HTTP {response.status}")
                    while chunk := response.read(1 << 20):
                        out.write(chunk)
                break
            except urllib.error.HTTPError as exc:
                if exc.code not in (429, 500, 502, 503, 504) or attempt == 4:
                    raise
                print(path.name, "temporary HTTP failure; retrying", flush=True)
                time.sleep(2 ** attempt)
        with zipfile.ZipFile(partial) as archive:
            assert archive.testzip() is None, path.name
        partial.replace(path)
    return job, path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--downloads", type=Path, required=True, help="GeoJSON from export-viirs-verification.js; contains temporary download URLs")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/remote-sensing/nightlights-boundaries/sources.json")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/ntl")
    parser.add_argument("--geometry", type=Path, default=ROOT / ".cache/boundary-nightlights/geometry")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--years", type=int, nargs="+")
    args = parser.parse_args()
    truststore.inject_into_ssl()
    jobs = [f["properties"] for f in json.loads(args.downloads.read_text())["features"]]
    if args.years:
        jobs = [j for j in jobs if j["year"] in args.years]
    sources = {x["year"]: x for x in json.loads(args.manifest.read_text()) if x["series"] == "viirs"}
    frames = {k: gpd.read_parquet(args.geometry / f"{k}_boundaries.parquet") for k in ("district", "ac", "pc")}
    directory = args.cache / "earthengine-verification"
    directory.mkdir(parents=True, exist_ok=True)
    reports = []
    cached_indices = None
    for year in sorted({j["year"] for j in jobs}):
        tiles = sorted((j for j in jobs if j["year"] == year), key=lambda x: (x["row"], x["col"]))
        expected_asset = f"NOAA/VIIRS/DNB/ANNUAL_V{'21' if year <= 2021 else '22'}/{year}0101"
        assert all(j["asset"] == expected_asset for j in tiles)
        assert len({(j["row"], j["col"]) for j in tiles}) == len(tiles)
        height = max(j["row"]+j["height"] for j in tiles)
        width = max(j["col"]+j["width"] for j in tiles)
        assert (height, width) == (7279, 7039)
        covered = np.zeros((height, width), dtype=np.uint8)
        no_obs = np.ones((height, width), dtype=bool)
        item = sources[year]
        mirror = args.cache / item["folder"] / item["name"]
        assert digest(mirror) == item["sha256"]
        compared, differing, tile_records = 0, 0, []
        with rasterio.open(mirror) as src, ThreadPoolExecutor(max_workers=4) as pool:
            first = tiles[0]
            transform = rasterio.Affine(*first["transform"])
            c0, r0 = (~src.transform) * (transform.c, transform.f)
            assert np.allclose([c0, r0], np.rint([c0, r0]), atol=1e-7, rtol=0)
            c0, r0 = int(round(c0)), int(round(r0))
            assert np.allclose(list(transform)[:6], list(src.window_transform(Window(c0, r0, width, height)))[:6], atol=1e-10, rtol=0)
            for job, path in pool.map(lambda j: fetch(j, directory), tiles):
                with zipfile.ZipFile(path) as archive:
                    names = [n for n in archive.namelist() if n.endswith(".tif")]
                assert len(names) == 1
                with rasterio.open("/vsizip/" + path.resolve().as_posix() + "/" + names[0]) as ref:
                    assert ref.crs == src.crs and ref.count == 2
                    assert ref.shape == (job["height"], job["width"])
                    assert ref.dtypes == ("float32", "float32")
                    assert np.allclose(list(ref.transform)[:6], job["transform"], atol=1e-10, rtol=0)
                    reference = ref.read(1)
                    coverage = ref.read(2, masked=True)
                    local = src.read(1, window=Window(c0+job["col"], r0+job["row"], job["width"], job["height"]))
                    delta = int(np.count_nonzero(reference.view(np.uint32) != local.view(np.uint32)))
                    compared += reference.size
                    differing += delta
                    rows = slice(job["row"], job["row"]+job["height"])
                    cols = slice(job["col"], job["col"]+job["width"])
                    covered[rows, cols] += 1
                    no_obs[rows, cols] = np.ma.getmaskarray(coverage) | ~np.isfinite(coverage.data) | (coverage.data <= 0)
                tile_records.append({k: job[k] for k in ("row", "col", "width", "height", "transform")})
                tile_records[-1].update(file=path.name, sha256=digest(path), differing_pixel_bits=delta)
                print(year, path.name, "compared; differing pixels:", delta, flush=True)
        assert (covered == 1).all(), "Tiles must cover the complete rectangle exactly once"
        if cached_indices is None:
            cached_indices = {k: polygon_indices(f, no_obs.shape, transform) for k, f in frames.items()}
        region_counts = {}
        for level, frame in frames.items():
            counts = [int(no_obs.ravel()[idx].sum()) for idx in cached_indices[level]]
            region_counts[level] = [{"region_id": frame.region_id.iloc[i], "pixels_without_observations": n}
                                    for i, n in enumerate(counts) if n]
        reports.append({"year": year, "reference_kind": "earth_engine", "asset": expected_asset,
                        "bands": ["average_masked", "cf_cvg"], "nodata_export_value": -9999,
                        "mirror_sha256": item["sha256"], "compared_pixels": int(compared),
                        "differing_pixel_bits": differing, "tiles": tile_records,
                        "regions_with_no_observation_pixels": region_counts})
        report = {"scope": "Every pixel in the common study rectangle; native source grid, no resampling.",
                  "checks": reports, "code_sha256": digest(__file__),
                  "export_code_sha256": digest(ROOT / "scripts/export-viirs-verification.js"),
                  "boundary_sha256": {k: digest(args.geometry / f"{k}_boundaries.parquet") for k in frames},
                  "all_study_regions_have_observations": not any(v for c in reports for v in c["regions_with_no_observation_pixels"].values())}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        assert differing == 0, f"{year}: reference radiance differs from local mirror"
        print(year, "full-grid source comparison passed", flush=True)


if __name__ == "__main__":
    main()
