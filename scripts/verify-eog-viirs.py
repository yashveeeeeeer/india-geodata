#!/usr/bin/env python3
"""Compare VIIRS mirror pixels with authenticated EOG originals over the study extent."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlparse

import geopandas as gpd
import numpy as np
import rasterio

from constituency_data import ROOT, digest, integer_window, polygon_indices


def open_path(path):
    return "/vsigzip/" + path.resolve().as_posix() if path.suffix == ".gz" else str(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/remote-sensing/nightlights-boundaries/sources.json")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/ntl")
    parser.add_argument("--originals", type=Path, required=True)
    parser.add_argument("--coverage-manifest", type=Path, required=True,
                        help="JSON list with year, name, url and sha256 for EOG cf_cvg files")
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--years", type=int, nargs="+", help="Verify only these years; a partial report cannot release the whole panel")
    args = parser.parse_args()
    sources = [x for x in json.loads(args.manifest.read_text()) if x["series"] == "viirs"]
    if args.years:
        sources = [x for x in sources if x["year"] in args.years]
        assert {x["year"] for x in sources} == set(args.years)
    coverage = {x["year"]: x for x in json.loads(args.coverage_manifest.read_text())}
    frames = {level: gpd.read_parquet(args.geometry / f"{level}_boundaries.parquet")
              for level in ("district", "ac", "pc")}
    bounds = np.array([f.total_bounds for f in frames.values()])
    bbox = (bounds[:, 0].min(), bounds[:, 1].min(), bounds[:, 2].max(), bounds[:, 3].max())
    checks = []
    for item in sources:
        original = args.originals / Path(urlparse(item["publisher_url"]).path).name
        mirror = args.cache / item["folder"] / item["name"]
        original_hash = digest(original)
        assert original_hash == item["publisher_sha256_reported_by_mirror"], original.name
        assert digest(mirror) == item["sha256"], mirror.name
        cvg_item = coverage[item["year"]]
        cvg_path = args.originals / cvg_item["name"]
        assert digest(cvg_path) == cvg_item["sha256"], cvg_path.name
        with rasterio.open(open_path(original)) as src, rasterio.open(mirror) as other:
            assert src.crs == other.crs and src.shape == other.shape
            assert src.transform == other.transform and src.dtypes == other.dtypes
            assert src.scales == other.scales and src.offsets == other.offsets
            window = integer_window(bbox, src.transform, src.width, src.height)
            transform = src.window_transform(window)
            a, b = src.read(1, window=window), other.read(1, window=window)
            assert a.dtype == np.float32
            differing = int(np.count_nonzero(a.view(np.uint32) != b.view(np.uint32)))
            assert differing == 0, (item["year"], differing)
            with rasterio.open(open_path(cvg_path)) as cvg:
                assert cvg.crs == src.crs and cvg.shape == src.shape and cvg.transform == src.transform
                count = cvg.read(1, window=window, masked=True)
        no_observations = np.ma.getmaskarray(count) | (count.data <= 0) | ~np.isfinite(count.data)
        region_counts = {}
        for level, frame in frames.items():
            indices = polygon_indices(frame, a.shape, transform)
            counts = [int(no_observations.ravel()[idx].sum()) for idx in indices]
            region_counts[level] = [{"region_id": frame.region_id.iloc[i], "pixels_without_observations": n}
                                    for i, n in enumerate(counts) if n]
        checks.append({"year": item["year"], "reference_kind": "eog_original", "eog_file": original.name,
                       "eog_url": item["publisher_url"], "eog_sha256": original_hash,
                       "mirror_sha256": item["sha256"], "compared_pixels": int(a.size),
                       "differing_pixel_bits": differing, "coverage_file": cvg_item,
                       "regions_with_no_observation_pixels": region_counts})
        print(item["year"], "source pixels identical; coverage checked", flush=True)
    report = {"scope": "All pixels in the bounding rectangle of the three prepared boundary editions, on the unchanged source grid.",
              "checks": checks, "code_sha256": digest(__file__),
              "boundary_sha256": {k: digest(args.geometry / f"{k}_boundaries.parquet") for k in frames},
              "all_study_regions_have_observations": not any(regions for c in checks for regions in c["regions_with_no_observation_pixels"].values())}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
