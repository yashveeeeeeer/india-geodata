"""Independent Jammu raster-window audit; never alters build or release files."""
from pathlib import Path
import argparse
import calendar
import hashlib
import json

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window
import shapely

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EXPECTED_WKB = "ab42f4823f195bf15acaf81e9836a5fd13a202ad376eceee7f85db680600aeda"
DATAMEET_HASHES = {
    ".shp":"b957908218b43eccf31bf6166bf2d01ed3a4576d6b218787334cb1756659ab51",
    ".dbf":"3c0fb374de0ddf04f2555dfadb97b195cc85b46f78dfd9b97849b6342b96cb41",
    ".prj":"a02a27b1d1982c8516d83398e85a3c8b1aef1713c13ef4d84d7bde17430c07c4",
    ".shx":"51ee75d53a908eb78daa5acfe713e514ff465729448e5870b9d23c1dc036be25",
}
BLOCKS_SHA256 = "bea8f01ef78af90a926cea8c31e9a7f56068643704ed58ad2089f3346b932197"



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


def geometry_review(build, datameet_path, blocks_path, review_path):
    """Check raw source bytes and exact recipe separately from raster aggregation.

    The passed review records the historical/source-map gate. This numerical
    audit does not turn its coarse footprint into an exact territorial boundary.
    """
    peer = read_json(review_path)
    expect(peer.get("checks_passed") is True, "Geometry review did not pass its declared scope")
    expect(peer.get("accepted_scope") == "coarse_fixed_jammu_research_only", "Unexpected geometry review scope")
    expect(peer.get("exact_historical_extent_verified") is False and peer.get("exact_administered_boundary_verified") is False,
           "Geometry review must retain both exact-extent limitations")
    source_hashes = {}
    for suffix, expected in DATAMEET_HASHES.items():
        path = datameet_path.with_suffix(suffix)
        actual = digest(path)
        expect(actual == expected, f"Unreviewed DataMeet source: {path.name}")
        source_hashes[path.name] = actual
    expect(digest(blocks_path) == BLOCKS_SHA256, "Unreviewed PMGSY block archive")
    source_hashes[blocks_path.name] = BLOCKS_SHA256
    original = gpd.read_file(datameet_path)
    blocks = gpd.read_file("zip://" + str(blocks_path.resolve()))
    expect(original.crs.to_epsg() == 4326 and blocks.crs.to_epsg() == 4326, "Source CRS differs from review")
    selected = original[(original.PC_NAME == "JAMMU") & (original.ST_CODE == "01") & original.PC_CODE.eq(6)]
    chosen = blocks[blocks.BLOCK_ID.isin([4348,7934])]
    expect(len(selected) == 1 and len(chosen) == 2, "Wrong Jammu source selection")
    expect(set(chosen.DISTRICT_I.astype(int)) == {453} and chosen.is_valid.all(), "Invalid or wrong-district blocks")
    base = selected.geometry.iloc[0]
    reference = base.union(chosen.geometry.union_all())
    expect(reference.is_valid and reference.geom_type == "Polygon" and len(reference.interiors) == 0, "Unexpected source union topology")
    expect(base.difference(reference).is_empty, "Source union removes part of the original PC")
    expect(hashlib.sha256(reference.wkb).hexdigest() == EXPECTED_WKB, "Raw-source formula differs from reviewed geometry")
    source_check = {"raw_source_union_exact":True,"geometry_repaired":True,
        "source_files_sha256":source_hashes,"candidate_wkb_sha256":EXPECTED_WKB,
        "geometry_review_sha256":digest(review_path),"accepted_scope":peer["accepted_scope"]}
    boundary = read_json(build / "boundary-build.json")
    edition = boundary["edition"]
    path = build / "geometry" / edition["prepared_file"]
    sha = digest(path)
    expect(sha == peer["prepared_geometry_sha256"], "Geometry review refers to different prepared geometry")
    expect(sha == edition["prepared_sha256"], "Prepared geometry hash differs from registry")
    frame = gpd.read_parquet(path)
    expect(len(frame) == 1 and frame.region_id.is_unique, "Exactly one Jammu research PC must be built")
    expect(frame.crs.to_epsg() == 4326 and frame.is_valid.all() and not frame.is_empty.any(), "Invalid prepared geometry")
    row = frame.iloc[0]
    pc_col = next((c for c in ("historical_pc_no", "pc_no", "pc") if c in frame), None)
    expect(pc_col is not None and int(row[pc_col]) == 6, "Unexpected historical PC")
    expect(hashlib.sha256(row.geometry.wkb).hexdigest() == EXPECTED_WKB, "Prepared geometry differs from reviewed raw-source union")
    expect(bool(row.geometry_repaired), "Repaired geometry flag was lost")
    expect(int(row.verified_election_year) == 2004 and bool(row.fixed_boundary_series), "Incorrect reference year or fixed geometry label")
    scope = " ".join(str(edition.get(k,"")) for k in ("label","caution","vintage"))
    scope += " " + str(row.get("geometry_status","")) + " " + str(row.get("geometry_caution",""))
    expect("coarse" in scope.lower() and "research" in scope.lower(), "Missing coarse research scope")
    expect(any(v in scope.lower() for v in ("not exact","not an exact","not certified")), "Missing exactness limitation")
    expect(row.get("exact_historical_extent_verified") == False and row.get("exact_administered_boundary_verified") == False, "Exact-extent uncertainty flags missing")
    for value in ("101.569", "9.303", "1.363", "20.626", "1.794", "6.256", "four"):
        expect(value in str(row.get("geometry_caution","")), f"Material uncertainty omitted: {value}")
    dates = str(row.get("geometry_source_reference_year","")) + " " + str(edition.get("vintage",""))
    expect("2019" in dates and "2022" in dates and any(v in dates.lower() for v in ("unknown","undocumented")), "Source publication dates or observation-date limitation missing")
    monthly_registry = read_json(build / "monthly-geometry/editions.json")
    entries = [e for e in monthly_registry["editions"] if e["available"]]
    expect(len(entries) == 1 and entries[0]["id"] == edition["id"], "Monthly geometry edition mismatch")
    monthly_path = build / "monthly-geometry" / entries[0]["prepared_file"]
    expect(digest(monthly_path) == sha == entries[0]["prepared_sha256"], "Annual/monthly geometry bytes differ")
    return frame, edition, {"prepared_geometry_sha256":sha,"source_union_review":source_check,
        "annual_monthly_geometry_identical":True,"geometry_repaired":True,
        "source_dates":dates,"edition_label":edition.get("label"),"edition_caution":edition.get("caution"),
        "geometry_audit_script_sha256":digest(__file__)}


def audit(args):
    frame, edition, geo = geometry_review(args.build, args.datameet, args.blocks, args.geometry_review)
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
        expect(len(table) == 1 and table.region_id.is_unique, f"{name}: unexpected rows")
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
        expect(len(table) == (10 if "monthly" in product else 1), f"{product}: wrong rows")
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
    expect(len(annual) == 115 and len(monthly) == 11,"Incomplete independent checks")
    return {"status":"passed_for_one_coarse_jammu_research_footprint","checked_on":"2026-11-29",
      "method":"Separate raster windows, direct Shapely pixel-centre containment, full metric recomputation and stacked monthly temporal reduction; no production mask or aggregation functions imported.",
      "geometry":geo,"boundary_uncertainty":"Coarse research geometry only; raster agreement does not verify exact historical extent, precise administered-area border or uncertain village identities.",
      "annual_source_count":115,"annual_polygon_checks":len(annual),"monthly_and_partial_polygon_checks":len(monthly),
      "annual_checks":annual,"monthly_checks":monthly,"annual_receipts_sha256":receipts,
      "monthly_sources_sha256":source_hashes,"monthly_receipt_sha256":digest(folder/"validation.json"),
      "manifest_sha256":digest(manifest_path),"script_sha256":digest(__file__),
      "same_reviewed_repaired_geometry_across_all_products":True,"public_metadata_edited":False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build",type=Path,required=True,help="Prepared geometry and annual/monthly build directory")
    parser.add_argument("--cache",type=Path,required=True,help="Cache containing nightlights-extended and ntl/verified-coverage")
    parser.add_argument("--repository",type=Path,default=ROOT,help="Repository containing the annual source manifest")
    parser.add_argument("--output",type=Path,required=True,help="New audit JSON, outside the source/build files")
    parser.add_argument("--datameet",type=Path,required=True,help="Original india_pc_2019.shp with sidecars")
    parser.add_argument("--blocks",type=Path,required=True,help="Original PMGSY Bound_Block/JammuAndKashmir.zip")
    parser.add_argument("--geometry-review",type=Path,required=True,help="Approved coarse-scope geometry-verification.json for this prepared build")
    parser.add_argument("--geometry-only",action="store_true")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        result = audit(args)
    except Exception as exc:
        result = {"status":"failed","error_type":type(exc).__name__,"error":str(exc),"script_sha256":digest(__file__)}
        args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
        raise
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:v for k,v in result.items() if k in ("status","annual_polygon_checks","monthly_and_partial_polygon_checks")}),flush=True)
