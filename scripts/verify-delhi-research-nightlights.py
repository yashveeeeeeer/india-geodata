"""Independent Delhi raster-window audit; never alters build or release files."""
from pathlib import Path
import argparse
import calendar
import hashlib
import json
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window
import shapely

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EXPECTED_WKB = {
    3: "87b44b6cc7a03fcd1e9ced49115ad0a069a322c01e236b32386812e2a34499dd",
    4: "c49a03f5325bd587586bc8486e53701eadb7ba23aaed62835cbdbdbcd86d0d3d",
}


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def expect(condition, message):
    if not condition:
        raise ValueError(message)


def close(actual, expected, label):
    expect(bool(np.isclose(actual, expected, rtol=1e-11, atol=1e-7, equal_nan=True)),
           f"{label}: independent {actual!r}, stored {expected!r}")


def window_and_inside(src, geometry):
    """Invert the affine directly and test centres, without GDAL rasterization."""
    expect(src.crs.to_epsg() == 4326, "Unexpected raster CRS")
    expect(src.transform.b == 0 and src.transform.d == 0, "Rotated raster unsupported")
    inv = ~src.transform
    xmin, ymin, xmax, ymax = geometry.bounds
    corners = [inv * (x, y) for x in (xmin, xmax) for y in (ymin, ymax)]
    c0 = max(0, int(np.floor(min(p[0] for p in corners))))
    c1 = min(src.width, int(np.ceil(max(p[0] for p in corners))))
    r0 = max(0, int(np.floor(min(p[1] for p in corners))))
    r1 = min(src.height, int(np.ceil(max(p[1] for p in corners))))
    expect(c1 > c0 and r1 > r0, "Empty raster window")
    rr, cc = np.mgrid[r0:r1, c0:c1]
    xx = src.transform.c + (cc + .5) * src.transform.a
    yy = src.transform.f + (rr + .5) * src.transform.e
    inside = shapely.contains_xy(geometry, xx, yy)
    return Window(c0, r0, c1-c0, r1-r0), inside


def metrics(values, inside, valid, record, label, threshold=False):
    chosen = values[inside & valid].astype(np.float64)
    result = {"grid_pixels": int(inside.sum()), "valid_pixels": len(chosen),
              "sum": float(chosen.sum()) if chosen.size else np.nan,
              "mean": float(chosen.mean()) if chosen.size else np.nan,
              "max": float(chosen.max()) if chosen.size else np.nan}
    if threshold:
        result.update(sum_gt7=float(chosen[chosen > 7].sum()) if chosen.size else np.nan,
                      lit_share_gt7=float((chosen > 7).mean()) if chosen.size else np.nan)
    for key, value in result.items():
        close(value, record[key], f"{label}/{key}")
    return {key: value if np.isfinite(value) else None for key, value in result.items()}


def source_metadata_equal(frame, table, label):
    columns = [c for c in frame if c != "geometry"]
    expect(set(columns).issubset(table), f"{label}: missing boundary metadata")
    expected = frame[columns].sort_values("region_id").reset_index(drop=True)
    for _, part in table.groupby([c for c in ("year", "month") if c in table], dropna=False):
        actual = part[columns].sort_values("region_id").reset_index(drop=True)
        pd.testing.assert_frame_equal(expected, actual, check_dtype=False, check_exact=True,
                                      obj=f"{label}: fixed boundary metadata")


def geometry_review(build, original_path):
    boundary = read_json(build / "boundary-build.json")
    edition = boundary["edition"]
    path = build / "geometry" / edition["prepared_file"]
    sha = digest(path)
    expect(sha == edition["prepared_sha256"], "Prepared geometry hash differs from registry")
    frame = gpd.read_parquet(path)
    original = gpd.read_parquet(original_path).set_index("PC_NO")
    expect(frame.crs.to_epsg() == 4326, "Unexpected prepared geometry CRS")
    expect(len(frame) == 2 and frame.region_id.is_unique, "Only two approved Delhi PCs may be built")
    expect(frame.geometry.is_valid.all() and not frame.geometry.is_empty.any(), "Invalid geometry")
    pc_col = next((c for c in ("PC_NO", "historical_pc_no", "pc_no", "pc") if c in frame), None)
    expect(pc_col is not None and set(frame[pc_col].astype(int)) == {3,4}, "Unexpected PC selection")
    comparisons = []
    for _, row in frame.iterrows():
        pc = int(row[pc_col])
        wkb = row.geometry.wkb
        expect(wkb == original.loc[pc].geometry.wkb, f"PC {pc} changed source coordinates")
        expect(hashlib.sha256(wkb).hexdigest() == EXPECTED_WKB[pc], f"PC {pc} differs from reviewed WKB")
        expect("coarse" in str(row.get("boundary_accuracy", "")).lower(), "Missing coarse research label")
        datum_text = str(row.get("original_crs_metadata", "")).lower()
        expect("working interpretation" in datum_text and any(word in datum_text for word in ("unverified", "unknown")), "Missing original datum uncertainty")
        expect(row.get("source_datum_verified", False) == False, "Original datum must remain unverified")
        expect(row.get("fine_polling_area_splits_verified") == False, "Fine splits must remain unverified")
        expect(int(row.get("verified_election_year", 0)) == 2004, "Unexpected reference year")
        expect(bool(row.get("fixed_boundary_series", False)), "Missing fixed-boundary declaration")
        comparisons.append({"region_id":row.region_id,"pc_no":pc,"original_wkb_equal":True,
                            "wkb_sha256":EXPECTED_WKB[pc],
                            "boundary_accuracy":str(row.boundary_accuracy),
                            "original_crs_metadata":str(row.original_crs_metadata),
                            "fine_polling_area_splits_verified":False})
    projected = frame.to_crs(6933)
    overlap = float(projected.geometry.iloc[0].intersection(projected.geometry.iloc[1]).area)
    expect(overlap < .001, f"Selected PCs overlap by {overlap} m²")
    monthly_registry = read_json(build / "monthly-geometry/editions.json")
    entries = [e for e in monthly_registry["editions"] if e["available"]]
    expect(len(entries) == 1 and entries[0]["id"] == edition["id"], "Monthly geometry edition mismatch")
    monthly_path = build / "monthly-geometry" / entries[0]["prepared_file"]
    expect(digest(monthly_path) == sha == entries[0]["prepared_sha256"], "Annual/monthly geometry bytes differ")
    return frame, edition, {"prepared_geometry_sha256":sha,"source_original_sha256":digest(original_path),
        "annual_monthly_geometry_identical":True,"mutual_overlap_m2":overlap,
        "edition_label":edition.get("label"),"edition_caution":edition.get("caution"),"seats":comparisons}


def audit(args):
    frame, edition, geo = geometry_review(args.build, args.original)
    eid = edition["id"]
    expected_hashes = {eid:geo["prepared_geometry_sha256"]}
    if args.geometry_only:
        return {"status":"geometry_checks_passed_rasters_not_yet_audited","geometry":geo}
    manifest_path = args.repository / "data/remote-sensing/nightlights-boundaries/sources.json"
    manifest = read_json(manifest_path)
    expect(len(manifest) == 115, "Unexpected annual source count")
    crop_dir = args.cache / "nightlights-extended/crops"
    annual = []
    receipts = {}
    for i, item in enumerate(manifest):
        name = f"{item['series']}_{item['year']}_{item.get('satellite','')}"
        folder = args.build / "annual" / name
        audit_path = folder / "validation.json"
        receipt = read_json(audit_path)
        crop_receipt = read_json(crop_dir / f"{name}.json")
        expect(receipt["manifest_item"] == item == crop_receipt["manifest_item"], f"{name}: manifest mismatch")
        expect(receipt["boundary_sha256"] == expected_hashes, f"{name}: changed geometry hash")
        expect(receipt["source"] == crop_receipt, f"{name}: source receipt differs")
        raster_path = crop_dir / f"{name}.tif"
        expect(digest(raster_path) == crop_receipt["crop_sha256"], f"{name}: crop hash mismatch")
        path = folder / f"{eid}.parquet"
        expect(digest(path) == receipt["panels_sha256"][eid], f"{name}: table hash mismatch")
        table = pd.read_parquet(path)
        expect(len(table) == 2 and table.region_id.is_unique, f"{name}: unexpected rows")
        expect(table.year.eq(item["year"]).all() and table.series.eq(item["series"]).all(), f"{name}: year or series mismatch")
        expect(table.satellite.eq(item.get("satellite", "")).all(), f"{name}: satellite mismatch")
        expect(table.source_status.eq(item["source_status"]).all() and table.source_file.eq(item["name"]).all(), f"{name}: source description mismatch")
        source_metadata_equal(frame, table, name)
        coverage = None
        if item["series"] == "viirs":
            cov = receipt["observation_coverage"]
            expect(cov["applied"], f"{name}: coverage mask omitted")
            cov_path = args.cache / "ntl/verified-coverage" / cov["mask_file"]
            expect(digest(cov_path) == cov["mask_sha256"], f"{name}: coverage hash mismatch")
            coverage = rasterio.open(cov_path)
        try:
            with rasterio.open(raster_path) as src:
                expect(tuple(src.transform)[:6] == tuple(crop_receipt["transform"]), f"{name}: transform mismatch")
                expect(list(src.shape) == crop_receipt["shape"], f"{name}: shape mismatch")
                if coverage:
                    expect(coverage.shape == src.shape and np.allclose(tuple(coverage.transform),tuple(src.transform),rtol=0,atol=1e-10), f"{name}: coverage alignment mismatch")
                for row in frame.itertuples():
                    window, inside = window_and_inside(src, row.geometry)
                    array = src.read(1, window=window, masked=True)
                    values = array.data
                    valid = ~np.ma.getmaskarray(array) & np.isfinite(values) & (values >= 0)
                    threshold = item["series"] in ("dmsp", "dmsp_like")
                    if threshold:
                        valid &= values <= 63
                    stored = table.set_index("region_id").loc[row.region_id]
                    if coverage:
                        observed = coverage.read(1, window=window).astype(bool)
                        valid &= observed
                        close(int((inside & ~observed).sum()), stored.pixels_without_observations, f"{name}/{row.region_id}/pixels_without_observations")
                    values_check = metrics(values, inside, valid, stored, f"{name}/{row.region_id}", threshold)
                    annual.append({"source":name,"region_id":row.region_id,**values_check})
        finally:
            if coverage:
                coverage.close()
        receipts[name] = digest(audit_path)
        if (i+1) % 10 == 0 or i+1 == len(manifest):
            print(f"Annual sources checked: {i+1}/{len(manifest)}", flush=True)

    folder = args.build / "monthly-panels"
    receipt = read_json(folder / "validation.json")
    expect(receipt["boundary_sha256"] == expected_hashes, "Monthly geometry hash mismatch")
    sources = receipt["sources"]
    months = [f"2026-{i:02d}" for i in range(1,11)]
    expect(receipt["months"] == months and [s["month"] for s in sources] == months, "Months are not Jan-Oct 2026")
    tables = {}
    for product in ("viirs-monthly-2026", "viirs-partial-2026"):
        path = folder / f"{eid}_{product}.parquet"
        expect(digest(path) == receipt["panels_sha256"][path.name], f"{product}: table hash mismatch")
        table = pd.read_parquet(path)
        expect(len(table) == 2 * (10 if "monthly" in product else 1), f"{product}: wrong rows")
        expect(table.year.eq(2026).all() and table.partial_year.all(), f"{product}: missing partial-year label")
        source_metadata_equal(frame, table, product)
        tables[product] = table
    monthly = []
    source_hashes = {}
    for source in sources:
        path = args.cache / "nightlights-extended/monthly" / source["file"]
        expect(digest(path) == source["sha256"] and source["differing_pixel_bits"] == 0, f"{source['month']}: source hash/identity mismatch")
        source_hashes[source["month"]] = source["sha256"]
    for row in frame.itertuples():
        observed_arrays, values_arrays, weight_arrays = [], [], []
        grid = None
        for source in sources:
            month = source["month"]
            path = args.cache / "nightlights-extended/monthly" / source["file"]
            with rasterio.open(path) as src:
                expect(src.count == 2 and src.descriptions == ("avg_rad","cf_cvg"), f"{month}: bands mismatch")
                expect(list(src.shape) == source["shape"] and tuple(src.transform)[:6] == tuple(source["transform"]), f"{month}: grid receipt mismatch")
                window, inside = window_and_inside(src, row.geometry)
                current_grid = (src.shape,tuple(src.transform),window.flatten())
                if grid is None:
                    grid = current_grid
                expect(grid == current_grid, "Monthly grids or windows differ")
                values, weights = src.read(window=window)
            valid = np.isfinite(values) & (values != -9999) & np.isfinite(weights) & (weights > 0)
            expect((weights[valid] == np.floor(weights[valid])).all(), "Fractional cloud-free observations")
            table = tables["viirs-monthly-2026"]
            selection = table[table.region_id.eq(row.region_id) & table.month.eq(month)]
            expect(len(selection) == 1, "Duplicate/missing region-month")
            stored = selection.iloc[0]
            expect(stored.source_file_sha256 == source["sha256"], "Monthly table source mismatch")
            expect(stored.period_start == month+"-01" and stored.period_end == month+f"-{calendar.monthrange(2026,int(month[-2:]))[1]}", "Monthly period mismatch")
            record = metrics(values, inside, valid, stored, f"{row.region_id}/{month}")
            chosen_weights = weights[inside & valid].astype(np.float64)
            close(chosen_weights.sum(),stored.cloud_free_observations_sum,"monthly coverage sum")
            close(chosen_weights.mean(),stored.cloud_free_observations_mean,"monthly coverage mean")
            close(int((inside & (weights <= 0)).sum()),stored.pixels_without_observations,"monthly absent observations")
            close(int((inside & valid & (values < 0)).sum()),stored.negative_observed_pixels,"monthly observed negatives")
            monthly.append({"region_id":row.region_id,"period":month,**record})
            observed_arrays.append(valid)
            values_arrays.append(np.where(valid, values.astype(np.float64),0))
            weight_arrays.append(np.where(valid, weights.astype(np.float64),0))
        # Separate stacked temporal reduction, rather than the builder's running sums.
        weights = np.stack(weight_arrays)
        denominator = weights.sum(axis=0,dtype=np.float64)
        numerator = (weights*np.stack(values_arrays)).sum(axis=0,dtype=np.float64)
        observed_count = np.stack(observed_arrays).sum(axis=0)
        valid = denominator > 0
        partial = np.divide(numerator,denominator,out=np.full(denominator.shape,np.nan),where=valid)
        table = tables["viirs-partial-2026"]
        selection = table[table.region_id.eq(row.region_id)]
        expect(len(selection) == 1, "Duplicate/missing partial-year record")
        stored = selection.iloc[0]
        expect(stored.period_start == "2026-01-01" and stored.period_end == "2026-10-31" and stored.months_count == 10 and stored.months_included == ",".join(months), "Partial-year extent mismatch")
        expect(stored.weighting == "cloud-free-observation-weighted mean per pixel", "Weighting description mismatch")
        record = metrics(partial,inside,valid,stored,f"{row.region_id}/partial-year")
        close(denominator[inside & valid].sum(),stored.cloud_free_observations_sum,"partial coverage sum")
        close(observed_count[inside & valid].mean(),stored.months_observed_mean,"partial observed months mean")
        close(observed_count[inside & valid].min(),stored.months_observed_min,"partial observed months min")
        close(int((inside & (observed_count == 10)).sum()),stored.pixels_with_all_months,"partial complete-month pixels")
        monthly.append({"region_id":row.region_id,"period":"partial-year",**record})
        print(f"Monthly and partial-year checked: {row.region_id}",flush=True)
    expect(len(annual) == 230 and len(monthly) == 22,"Incomplete independent checks")
    return {"status":"passed_for_two_coarse_research_footprints","checked_on":"2026-11-29",
      "method":"Separate raster windows, direct Shapely pixel-centre containment, full metric recomputation and stacked monthly temporal reduction; no production mask or aggregation functions imported.",
      "geometry":geo,"boundary_uncertainty":"Coarse research geometry only; raster agreement does not verify fine electoral splits or original datum.",
      "annual_source_count":115,"annual_polygon_checks":len(annual),"monthly_and_partial_polygon_checks":len(monthly),
      "annual_checks":annual,"monthly_checks":monthly,"annual_receipts_sha256":receipts,
      "monthly_sources_sha256":source_hashes,"monthly_receipt_sha256":digest(folder/"validation.json"),
      "manifest_sha256":digest(manifest_path),"script_sha256":digest(__file__),
      "unchanged_geometry_across_all_products":True,"public_metadata_edited":False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build",type=Path,default=ROOT/".cache/historical-pc-delhi-build")
    parser.add_argument("--cache",type=Path,default=ROOT/".cache")
    parser.add_argument("--repository",type=Path,default=ROOT)
    parser.add_argument("--original",type=Path,required=True,help="Unchanged cached original Delhi PC GeoParquet; reviewed WKB hashes are required")
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--geometry-only",action="store_true")
    args = parser.parse_args()
    try:
        result = audit(args)
    except Exception as exc:
        result = {"status":"failed","error_type":type(exc).__name__,"error":str(exc),"script_sha256":digest(__file__)}
        args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
        raise
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:v for k,v in result.items() if k in ("status","annual_polygon_checks","monthly_and_partial_polygon_checks")}),flush=True)
