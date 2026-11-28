"""Independently check reused polygons, reference placement, tables and every raster year."""
import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import shapely
from rasterio.windows import from_bounds, Window

from constituency_data import ROOT, digest, polygonal


def close(actual, expected, label):
    if not np.isclose(actual, expected, rtol=1e-11, atol=1e-7, equal_nan=True):
        raise ValueError(f"Value mismatch: {label}: {actual} != {expected}")


def centre_mask(src, geometry):
    """Direct point containment; do not use the production GDAL rasterizer."""
    window = from_bounds(*geometry.bounds, transform=src.transform)
    c0, r0 = max(0, int(np.floor(window.col_off))), max(0, int(np.floor(window.row_off)))
    c1 = min(src.width, int(np.ceil(window.col_off + window.width)))
    r1 = min(src.height, int(np.ceil(window.row_off + window.height)))
    window = Window(c0, r0, c1-c0, r1-r0)
    rr, cc = np.mgrid[r0:r1, c0:c1]
    xx = src.transform.c + (cc + .5) * src.transform.a
    yy = src.transform.f + (rr + .5) * src.transform.e
    return window, shapely.contains_xy(geometry, xx, yy)


def check_values(values, inside, valid, record, prefix="", threshold=False):
    selected = values[inside & valid].astype(np.float64)
    metrics = {"grid_pixels": int(inside.sum()), "valid_pixels": len(selected),
               "sum": selected.sum() if len(selected) else np.nan,
               "mean": selected.mean() if len(selected) else np.nan,
               "max": selected.max() if len(selected) else np.nan}
    if threshold:
        metrics.update(sum_gt7=selected[selected > 7].sum() if len(selected) else np.nan,
                       lit_share_gt7=(selected > 7).mean() if len(selected) else np.nan)
    for key, value in metrics.items():
        close(value, record[prefix + key], prefix + key)
    return {key: float(value) if np.isfinite(value) else None for key, value in metrics.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--local-gis", type=Path, required=True)
    parser.add_argument("--build", type=Path, required=True)
    args = parser.parse_args()
    evidence = ROOT / "data/electoral/historical-review/remaining-31"
    p = json.loads((evidence / "provenance.json").read_text(encoding="utf-8"))
    build = json.loads((args.build / "retained-build.json").read_text(encoding="utf-8"))
    assert build["provenance_sha256"] == digest(evidence / "provenance.json")
    assert build["code_sha256"] == digest(ROOT / "scripts/build-retained-historical-pc.py")
    mapping = pd.read_csv(evidence / "reuse-mapping.csv", keep_default_na=False)
    assert digest(evidence / "reuse-mapping.csv") == p["mapping_sha256"]
    original_path = args.cache / "boundary-nightlights/geometry/pc_boundaries.parquet"
    assert digest(original_path) == p["prepared_pc_sha256"]
    original = gpd.read_parquet(original_path).set_index("region_id")
    frame = gpd.read_parquet(args.build / "india-pc-historical-retained-2004.parquet")
    geojson = gpd.read_file(args.build / "india-pc-historical-retained-2004.geojson").set_index("region_id")
    assert len(frame) == len(mapping) == 7 and frame.region_id.is_unique
    assert frame.crs.to_epsg() == 4326 and frame.geometry.is_valid.all() and not frame.geometry.is_empty.any()
    roster = pd.read_csv(ROOT / "data/electoral/historical-review/pc-identity-coverage.csv").set_index(["state_code", "pc_no"])
    for row in frame.itertuples():
        assert row.geometry.equals_exact(original.loc[row.reused_from_region_id].geometry, 0)
        assert row.geometry.equals(geojson.loc[row.region_id].geometry)
        assert row.historical_pc_name == roster.loc[(row.historical_state_code, row.historical_pc_no)].archive_name
        assert row.verified_election_year == 2004 and row.geometry_source_reference_year == 2019
    census_path = args.cache / "boundary-nightlights/geometry/district_boundaries.parquet"
    assert digest(census_path) == p["census2011_reference_sha256"]
    census = gpd.read_parquet(census_path).to_crs(6933)
    ac_path = args.cache / "electoral/sources/pre2008/AC_All_Final.shp"
    for name, value in p["corrected_ac_components"].items():
        assert digest(ac_path.parent / name) == value
    assembly = gpd.read_file(ac_path).to_crs(6933)
    assembly.geometry = assembly.geometry.map(polygonal)
    susewind_path = args.local_gis / "indian_admin_boundaries/releases/constituencies/Susewind_Parliament_Constituencies_2014.parquet"
    assert digest(susewind_path) == p["susewind_reference_sha256"]
    susewind = gpd.read_parquet(susewind_path).to_crs(6933)
    comparisons = []
    def compare(shape, reference, label, identity):
        reference = polygonal(reference)
        iou = shape.intersection(reference).area / shape.union(reference).area
        distance = shape.centroid.distance(reference.centroid) / 1000
        assert iou >= .9 and distance <= 5, (identity, label, iou, distance)
        comparisons.append({"region_id": identity, "reference": label, "intersection_over_union": iou,
                            "centroid_distance_km": distance, "reference_uncovered_share": reference.difference(shape).area/reference.area})
    for row in frame.to_crs(6933).itertuples():
        code = row.historical_state_code
        if code == "S02":
            selected = assembly[assembly.ST_CODE.eq(code) & (assembly.AC_NO.le(33) if row.historical_pc_no == 1 else assembly.AC_NO.ge(34))]
            assert len(selected) == (33 if row.historical_pc_no == 1 else 27)
            compare(row.geometry, shapely.union_all(selected.geometry.array), "1989 membership union of corrected ACs", row.region_id)
            ref = susewind[susewind.state.eq("Arunachal Pradesh") & susewind.pc.eq(row.historical_pc_no)]
            assert len(ref) == 1
            compare(row.geometry, ref.geometry.iloc[0], "Susewind 2014 PC", row.region_id)
        else:
            name = {"S16":"Mizoram", "S17":"Nagaland", "S21":"Sikkim", "U02":"Chandigarh", "U03":"Dadara & Nagar Havelli"}[code]
            ref = census[census.state_name.eq(name)]
            assert len(ref)
            compare(row.geometry, shapely.union_all(ref.geometry.array), "Census 2011 territory", row.region_id)
    projected = frame.to_crs(6933)
    overlap = max(0, projected.area.sum() - shapely.union_all(projected.geometry.array).area)
    assert overlap < 1, overlap
    arunachal = shapely.union_all(projected[projected.historical_state_code.eq("S02")].geometry.array)
    compare(arunachal, shapely.union_all(census[census.state_name.eq("Arunanchal Pradesh")].geometry.array), "Census 2011 whole-state coverage", "S02:both")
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
        print(name, "7 independent polygon checks passed", flush=True)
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
    assert len(checks) == 805 and len(monthly_checks) == 77
    report = {"checked_on":"2026-11-29", "publication_gate":"passed", "code_sha256":digest(__file__),
              "build_receipt_sha256":digest(args.build / "retained-build.json"), "geometry_reuses":7,
              "verified_reference_year":2004, "approximate_research_geometry":True,
              "reference_comparisons":comparisons, "overlap_square_metres":overlap,
              "unchanged_source_value_cells_checked":value_cells, "independent_annual_checks":len(checks),
              "independent_monthly_and_partial_checks":len(monthly_checks),
              "annual_checks":checks, "monthly_checks":monthly_checks}
    (args.build / "retained-verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Publication gate passed for 7 reused polygons and all five products.")


if __name__ == "__main__":
    main()
