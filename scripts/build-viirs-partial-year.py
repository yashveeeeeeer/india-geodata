#!/usr/bin/env python3
"""Build monthly and explicitly partial-year VIIRS panels from verified native pixels."""

import argparse
import calendar
import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

from constituency_data import ROOT, digest, polygon_indices, zonal, independent_pixel_check


def weighted_partial(radiance, observations):
    """Reference calculation, including observed negative radiance and missing months."""
    valid = np.isfinite(radiance) & np.isfinite(observations) & (radiance != -9999) & (observations > 0)
    weights = np.where(valid, observations, 0).astype(np.float64)
    denominator = weights.sum(axis=0)
    numerator = (np.where(valid, radiance, 0) * weights).sum(axis=0)
    return np.divide(numerator, denominator, out=np.full(denominator.shape, np.nan), where=denominator > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--monthly", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    registry = json.loads((args.geometry / "editions.json").read_text(encoding="utf-8"))
    entries = [e for e in registry["editions"] if e["available"]]
    frames = {e["id"]: gpd.read_parquet(args.geometry / e["prepared_file"]) for e in entries}
    hashes = {e["id"]: digest(args.geometry / e["prepared_file"]) for e in entries}
    assert hashes == {e["id"]: e["prepared_sha256"] for e in entries}
    ee = json.loads((args.monthly / "earthengine-monthly-verification.json").read_text())
    assert ee["code_sha256"] == digest(ROOT / "scripts/fetch-viirs-monthly.py")
    assert ee["export_code_sha256"] == digest(ROOT / "scripts/export-viirs-monthly-2026.js")
    sources = list(ee["months"])
    for path in sorted(args.monthly.glob("eog-2026-*-verification.json")):
        source = json.loads(path.read_text())
        assert source["code_sha256"] == digest(ROOT / "scripts/prepare-eog-monthly.py")
        sources.append(source)
    sources.sort(key=lambda x: x["month"])
    months = [x["month"] for x in sources]
    assert months == [f"2026-{m:02d}" for m in range(1, len(months)+1)], months
    assert 1 <= len(months) < 12, "This output is specifically partial-year"
    samples = {eid: sorted(set([0, len(frame)//2, len(frame)-1, *frame.area_km2.nsmallest(2).index,
                                *frame.area_km2.nlargest(2).index])) for eid, frame in frames.items()}
    indices, independent_cache, parts = {}, {}, {eid: [] for eid in frames}
    audit = {"code_sha256": digest(__file__), "shared_code_sha256": digest(ROOT / "scripts/constituency_data.py"),
             "boundary_sha256": hashes, "months": months, "sources": sources, "partial_year": True,
             "weighting": "Per pixel, sum(monthly average radiance * cloud-free observations) / sum(cloud-free observations)",
             "negative_observed_radiance": "retained", "independent_checks": {}, "panels_sha256": {}}
    numerator = denominator = observed_months = None
    temporal_values, temporal_weights = [], []
    for source in sources:
        path = args.monthly / source["file"]
        assert digest(path) == source["sha256"] and source["differing_pixel_bits"] == 0
        with rasterio.open(path) as src:
            assert src.crs.to_epsg() == 4326 and src.count == 2 and src.descriptions == ("avg_rad", "cf_cvg")
            assert list(src.shape) == source["shape"] and tuple(src.transform)[:6] == tuple(source["transform"])
            values, cf = src.read()
            if numerator is None:
                transform = src.transform
                numerator = np.zeros(src.shape, dtype=np.float64)
                denominator = np.zeros(src.shape, dtype=np.float64)
                observed_months = np.zeros(src.shape, dtype=np.uint8)
                test_pixels = np.linspace(0, values.size-1, 4096, dtype=np.int64)
                for eid, frame in frames.items():
                    indices[eid] = [x.astype(np.int32) for x in polygon_indices(frame, src.shape, transform)]
            assert values.shape == numerator.shape and src.transform == transform
        valid = np.isfinite(values) & (values != -9999) & np.isfinite(cf) & (cf > 0)
        assert (cf[valid] == np.floor(cf[valid])).all()
        numerator += np.where(valid, values.astype(np.float64) * cf, 0)
        denominator += np.where(valid, cf, 0)
        observed_months += valid
        temporal_values.append(values.ravel()[test_pixels])
        temporal_weights.append(cf.ravel()[test_pixels])
        checks = {}
        for eid, frame in frames.items():
            idx = indices[eid]
            metrics = zonal(values, idx, valid)
            coverage = zonal(cf, idx, valid)
            panel = pd.concat([frame.drop(columns="geometry").reset_index(drop=True), metrics], axis=1)
            panel["year"], panel["month"], panel["partial_year"] = 2026, source["month"], True
            panel["period_start"] = source["month"] + "-01"
            panel["period_end"] = source["month"] + f"-{calendar.monthrange(2026,int(source['month'][-2:]))[1]}"
            panel["cloud_free_observations_sum"] = coverage["sum"]
            panel["cloud_free_observations_mean"] = coverage["mean"]
            panel["pixels_without_observations"] = [int((cf.ravel()[x] <= 0).sum()) for x in idx]
            panel["negative_observed_pixels"] = [int(((values.ravel()[x] < 0) & valid.ravel()[x]).sum()) for x in idx]
            panel["source_status"] = "VIIRS monthly V1 vcmslcfg, not annual background-masked"
            panel["source_file_sha256"] = source["sha256"]
            parts[eid].append(panel)
            checks[eid] = independent_pixel_check(values, valid, frame, idx, transform, samples[eid], independent_cache)
        audit["independent_checks"][source["month"]] = checks
        print(source["month"], len(frames), "editions verified", flush=True)
    valid = denominator > 0
    partial = np.divide(numerator, denominator, out=np.full(numerator.shape, np.nan), where=valid)
    reference = weighted_partial(np.stack(temporal_values), np.stack(temporal_weights))
    assert np.allclose(reference, partial.ravel()[test_pixels], rtol=1e-12, atol=1e-12, equal_nan=True)
    audit["independent_temporal_checks"] = {"sampled_pixels": len(test_pixels), "differing_values": 0,
                                            "reference": "Separate stacked month-by-pixel weighted reduction"}
    args.output.mkdir(parents=True, exist_ok=True)
    partial_checks = {}
    for eid, frame in frames.items():
        idx = indices[eid]
        monthly = pd.concat(parts[eid], ignore_index=True).sort_values(["region_id", "month"])
        metrics = zonal(partial, idx, valid)
        panel = pd.concat([frame.drop(columns="geometry").reset_index(drop=True), metrics], axis=1)
        panel["year"], panel["partial_year"] = 2026, True
        panel["period_start"], panel["period_end"] = "2026-01-01", monthly.period_end.max()
        panel["months_included"], panel["months_count"] = ",".join(months), len(months)
        panel["months_observed_mean"] = zonal(observed_months, idx, valid)["mean"]
        panel["months_observed_min"] = [int(observed_months.ravel()[x[valid.ravel()[x]]].min())
                                         if valid.ravel()[x].any() else np.nan for x in idx]
        panel["pixels_with_all_months"] = [int((observed_months.ravel()[x] == len(months)).sum()) for x in idx]
        panel["cloud_free_observations_sum"] = zonal(denominator, idx, valid)["sum"]
        panel["weighting"] = "cloud-free-observation-weighted mean per pixel"
        panel["source_status"] = "VIIRS monthly V1 vcmslcfg partial-year composite, not an annual product"
        partial_checks[eid] = independent_pixel_check(partial, valid, frame, idx, transform, samples[eid], independent_cache)
        for product, table in (("viirs-monthly-2026", monthly), ("viirs-partial-2026", panel)):
            path = args.output / f"{eid}_{product}.parquet"
            table.to_parquet(path, index=False)
            audit["panels_sha256"][path.name] = digest(path)
    audit["independent_checks"]["partial-year"] = partial_checks
    (args.output / "validation.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(len(frames)*2, "monthly and partial-year panels verified", flush=True)


if __name__ == "__main__":
    main()
