"""Verify reused historical identities against district references and source raster pixels."""
import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import shapely

from constituency_data import ROOT, digest, polygonal
import importlib.util
_spec = importlib.util.spec_from_file_location("retained_checks", ROOT / "scripts/verify-retained-historical-pc.py")
_checks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_checks)
centre_mask, check_values = _checks.centre_mask, _checks.check_values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--build", type=Path, required=True)
    args = parser.parse_args()
    evidence = args.evidence.resolve()
    p = json.loads((evidence / "provenance.json").read_text(encoding="utf-8"))
    build = json.loads((args.build / "build.json").read_text(encoding="utf-8"))
    assert build["provenance_sha256"] == digest(evidence / "provenance.json")
    assert build["code_sha256"] == digest(ROOT / "scripts/package-reviewed-pc-reuse.py")
    mapping = pd.read_csv(evidence / "reuse-mapping.csv", keep_default_na=False)
    assert digest(evidence / "reuse-mapping.csv") == p["mapping_sha256"]
    original_path = args.cache / "boundary-nightlights/geometry/pc_boundaries.parquet"
    assert digest(original_path) == p["prepared_pc_sha256"]
    original = gpd.read_parquet(original_path).set_index("region_id")
    count = p["seat_count"]
    assert build["subset_code_sha256"] == digest(ROOT / "scripts/build-retained-historical-pc.py")
    frame = gpd.read_parquet(args.build / (p["boundary_stem"] + ".parquet"))
    geojson = gpd.read_file(args.build / (p["boundary_stem"] + ".geojson")).set_index("region_id")
    assert len(frame) == len(mapping) == count and frame.region_id.is_unique
    assert frame.crs.to_epsg() == 4326 and frame.geometry.is_valid.all() and not frame.geometry.is_empty.any()
    roster = pd.read_csv(ROOT / "data/electoral/historical-review/pc-identity-coverage.csv").set_index(["state_code", "pc_no"])
    for row in frame.itertuples():
        assert row.geometry.equals_exact(original.loc[row.reused_from_region_id].geometry, 0)
        assert row.geometry.equals(geojson.loc[row.region_id].geometry)
        assert row.historical_pc_name == roster.loc[(row.historical_state_code, row.historical_pc_no)].archive_name
        assert row.verified_election_year == 2004 and row.geometry_source_reference_year == 2019
    reference_path = evidence / "reference-districts.parquet"
    assert digest(reference_path) == p["reference_subset_sha256"]
    reference = gpd.read_parquet(reference_path).to_crs(6933)
    assert reference.crs.to_epsg() == 6933
    reference.geometry = reference.geometry.map(polygonal)
    projected = frame.to_crs(6933)
    comparisons = []
    for row in projected.itertuples():
        names = p["reference_membership"][str(row.historical_pc_no)]
        selected = reference[reference.District_C.isin(names)]
        assert set(selected.District_C) == set(names) and len(selected) == len(names)
        ref = shapely.union_all(selected.geometry.array)
        shape = row.geometry
        iou = shape.intersection(ref).area / shape.union(ref).area
        distance = shape.centroid.distance(ref.centroid) / 1000
        assert iou >= p["placement_gate"]["minimum_iou"] and distance <= p["placement_gate"]["maximum_centroid_km"]
        comparisons.append({"region_id": row.region_id, "reference": "Local SOI district union",
                            "districts": names, "intersection_over_union": iou,
                            "centroid_distance_km": distance,
                            "reference_uncovered_share": ref.difference(shape).area / ref.area,
                            "candidate_outside_reference_share": shape.difference(ref).area / shape.area,
                            "candidate_area_km2": shape.area / 1e6, "reference_area_km2": ref.area / 1e6})
    overlap = max(0, projected.area.sum() - shapely.union_all(projected.geometry.array).area)
    assert overlap < 1, overlap
    for item in build["boundary_files"]:
        path = args.build / item["file"]
        assert digest(path) == item["sha256"] and path.stat().st_size == item["bytes"]
    # Compare every column retained from the source, not just sums or row counts.
    panels, value_cells = {}, 0
    for record in p["source_panels"]:
        source_path = args.cache / record["cache_path"]
        assert digest(source_path) == record["sha256"]
        source = pd.read_parquet(source_path)
        source = source[source.region_id.isin(mapping.reused_from_region_id)].copy()
        product = record["product"]
        for output in [f for f in build["files"] if f["product"] == product]:
            path = args.build / output["file"]
            assert digest(path) == output["sha256"] and path.stat().st_size == output["bytes"]
            string_columns = source.select_dtypes(include=["object", "string"]).columns
            table = pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path, dtype={c:str for c in string_columns}, float_precision="round_trip", keep_default_na=False, na_values=[""])
            if path.suffix == ".csv":
                for column in string_columns:
                    if source[column].notna().all(): table[column] = table[column].fillna("")
            restored = table.copy()
            restored["region_id"] = restored.reused_from_region_id
            restored["boundary_edition"] = restored.geometry_source_edition
            restored = restored[source.columns]
            keys = ["region_id", "year"] + (["satellite"] if product == "dmsp" else [])
            if product == "viirs-monthly-2026": keys.append("month")
            expected = source.sort_values(keys).reset_index(drop=True)
            actual = restored.sort_values(keys).reset_index(drop=True)
            pd.testing.assert_frame_equal(expected, actual, check_dtype=False, check_exact=True)
            value_cells += len(actual) * len(actual.columns)
            if path.suffix == ".parquet": panels[product] = table
    annual = json.loads((ROOT / "docs/nightlights/annual-validation.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "data/remote-sensing/nightlights-boundaries/sources.json").read_text(encoding="utf-8"))
    checks = []
    for item in manifest:
        name = f"{item['series']}_{item['year']}_{item.get('satellite','')}"
        folder = args.cache / "nightlights-extended/crops"
        receipt = json.loads((folder / (name + ".json")).read_text(encoding="utf-8"))
        path = folder / (name + ".tif")
        assert receipt["manifest_item"] == item and digest(path) == receipt["crop_sha256"]
        baseline = next(a for a in annual if a["manifest_item"] == item)
        assert receipt["source_sha256"] == baseline["source_sha256"]
        assert baseline["boundary_sha256"]["pc"] == p["prepared_pc_sha256"]
        coverage = None
        if item["series"] == "viirs":
            cov = baseline["observation_coverage"]
            covpath = args.cache / "ntl/verified-coverage" / cov["mask_file"]
            assert cov["applied"] and digest(covpath) == cov["mask_sha256"]
            coverage = rasterio.open(covpath)
        harmonized = item["series"].endswith("_like")
        table = panels["harmonized" if harmonized else item["series"]]
        prefix = item["series"] + "_" if harmonized else ""
        with rasterio.open(path) as src:
            assert src.crs.to_epsg() == 4326
            if coverage: assert coverage.transform == src.transform and coverage.shape == src.shape
            for row in frame.itertuples():
                selected = table[table.region_id.eq(row.region_id) & table.year.eq(item["year"])]
                if item["series"] == "dmsp": selected = selected[selected.satellite.eq(item["satellite"])]
                assert len(selected) == 1
                window, inside = centre_mask(src, row.geometry)
                arr = src.read(1, window=window, masked=True)
                values = arr.data
                valid = ~np.ma.getmaskarray(arr) & np.isfinite(values) & (values >= 0)
                threshold = item["series"] in ("dmsp", "dmsp_like")
                if threshold: valid &= values <= 63
                if coverage: valid &= coverage.read(1, window=window).astype(bool)
                metrics = check_values(values, inside, valid, selected.iloc[0], prefix, threshold)
                checks.append({"region_id":row.region_id, "source":name, **metrics})
        if coverage: coverage.close()
        print(name, count, "independent polygon checks passed", flush=True)
    monthly = json.loads((ROOT / "docs/nightlights/monthly-validation.json").read_text(encoding="utf-8"))
    assert monthly["boundary_sha256"]["datameet-pc"] == p["prepared_pc_sha256"]
    monthly_checks = []
    for row in frame.itertuples():
        values_by_month, weights_by_month = [], []
        for source in monthly["sources"]:
            path = args.cache / "nightlights-extended/monthly" / source["file"]
            assert digest(path) == source["sha256"] and source["differing_pixel_bits"] == 0
            with rasterio.open(path) as src:
                window, inside = centre_mask(src, row.geometry)
                values, weights = src.read(window=window)
            valid = np.isfinite(values) & (values != -9999) & np.isfinite(weights) & (weights > 0)
            record = panels["viirs-monthly-2026"]
            record = record[record.region_id.eq(row.region_id) & record.month.eq(source["month"])].iloc[0]
            metrics = check_values(values, inside, valid, record)
            values_by_month.append(np.where(valid, values.astype(np.float64), 0))
            weights_by_month.append(np.where(valid, weights, 0))
            monthly_checks.append({"region_id":row.region_id, "period":source["month"], **metrics})
        weights = np.stack(weights_by_month).sum(axis=0, dtype=np.float64)
        radiance = (np.stack(values_by_month) * np.stack(weights_by_month)).sum(axis=0, dtype=np.float64)
        partial = np.divide(radiance, weights, out=np.full(weights.shape, np.nan), where=weights > 0)
        record = panels["viirs-partial-2026"]
        record = record[record.region_id.eq(row.region_id)].iloc[0]
        assert record.months_count == 10 and record.partial_year and record.period_end == "2026-10-31"
        monthly_checks.append({"region_id":row.region_id, "period":"partial-year", **check_values(partial, inside, weights > 0, record)})
    assert len(checks) == count * 115 and len(monthly_checks) == count * 11
    report = {"checked_on":p["checked_on"], "publication_gate":"passed", "code_sha256":digest(__file__),
              "build_receipt_sha256":digest(args.build / "build.json"),
              "metric_checker_sha256":digest(ROOT / "scripts/verify-retained-historical-pc.py"), "geometry_reuses":count,
              "verified_reference_year":2004, "approximate_research_geometry":True,
              "reference_comparisons":comparisons, "overlap_square_metres":overlap,
              "unchanged_source_value_cells_checked":value_cells, "independent_annual_checks":len(checks),
              "independent_monthly_and_partial_checks":len(monthly_checks),
              "annual_checks":checks, "monthly_checks":monthly_checks}
    (args.build / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Publication gate passed for {count} reused polygons and all five products.")


if __name__ == "__main__":
    main()
