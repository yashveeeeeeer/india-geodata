"""Append full-region checks after a separate complete numerical audit passes.

Production builders retain their sampled checks. This command preserves their
original validation files byte-for-byte under production-validation-snapshots,
then appends explicitly labelled checks for the unsampled regions. It never
changes geometry or panel values. A separate raster-window audit must already
cover every annual, monthly and partial-year region.

Example:
  python scripts/extend-research-nightlights-checks.py --build /path/to/build \
    --cache /path/to/cache --audit /path/to/full-raster-audit.json \
    --output /path/to/check-extension.json
"""

import argparse
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import Window
import shapely


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def require(value, message):
    if not value:
        raise ValueError(message)


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def independent_membership(src, geometry):
    """Compare fresh local GDAL masks with direct Shapely pixel-centre tests."""
    require(src.crs.to_epsg() == 4326, "Unexpected raster CRS")
    require(src.transform.b == 0 and src.transform.d == 0, "Rotated source grid")
    inverse = ~src.transform
    xmin, ymin, xmax, ymax = geometry.bounds
    corners = [inverse * (x, y) for x in (xmin, xmax) for y in (ymin, ymax)]
    c0 = max(0, int(np.floor(min(p[0] for p in corners))))
    c1 = min(src.width, int(np.ceil(max(p[0] for p in corners))))
    r0 = max(0, int(np.floor(min(p[1] for p in corners))))
    r1 = min(src.height, int(np.ceil(max(p[1] for p in corners))))
    require(c1 > c0 and r1 > r0, "Empty geometry window")
    window = Window(c0, r0, c1-c0, r1-r0)
    rr, cc = np.mgrid[r0:r1, c0:c1]
    xx = src.transform.c + (cc + .5) * src.transform.a
    yy = src.transform.f + (rr + .5) * src.transform.e
    point_mask = shapely.contains_xy(geometry, xx, yy)
    raster_mask = geometry_mask([geometry], out_shape=point_mask.shape,
                               transform=src.window_transform(window), invert=True,
                               all_touched=False)
    different = point_mask ^ raster_mask
    unexplained = different & ~shapely.intersects_xy(geometry.boundary, xx, yy)
    require(not unexplained.any(), "Unexplained pixel membership difference")
    return int(point_mask.sum()), int(different.sum()), int(unexplained.sum())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("build", "cache", "audit", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    audit = read(args.audit)
    require(audit["status"] == "passed_for_reviewed_fixed_research_footprints", "Full numerical audit did not pass")
    entry = read(args.build / "boundary-build.json")["edition"]
    eid = entry["id"]
    geometry = args.build / "geometry" / entry["prepared_file"]
    require(sha(geometry) == audit["geometry"]["prepared_geometry_sha256"] == entry["prepared_sha256"], "Geometry hash changed")
    frame = gpd.read_parquet(geometry)
    regions = frame.region_id.tolist()
    require(audit["annual_polygon_checks"] == 115*len(frame), "Incomplete annual audit")
    require(audit["monthly_and_partial_polygon_checks"] == 11*len(frame), "Incomplete monthly audit")
    annual = {(r["source"], r["region_id"]): r for r in audit["annual_checks"]}
    monthly = {(r["period"], r["region_id"]): r for r in audit["monthly_checks"]}
    require(len(annual) == 115*len(frame) and len(monthly) == 11*len(frame), "Duplicate or missing audit rows")
    audit_sha = sha(args.audit)
    code_sha = sha(__file__)
    snapshots = args.build / "production-validation-snapshots"
    output_records = []
    membership_cache = {}

    def complete(original_checks, table, raster, metric_rows):
        require(len({r["region_id"] for r in original_checks}) == len(original_checks), "Duplicate sampled checks")
        by_region = {r["region_id"]: dict(r) for r in original_checks}
        require(set(by_region).issubset(regions), "Unknown sampled region")
        added = []
        with rasterio.open(raster) as src:
            for row in frame.itertuples():
                if row.region_id in by_region:
                    continue
                key = (hash(row.geometry), src.shape, tuple(src.transform))
                if key not in membership_cache:
                    membership_cache[key] = independent_membership(src, row.geometry)
                pixels, ties, differences = membership_cache[key]
                verified = metric_rows[row.region_id]
                require(pixels == verified["grid_pixels"], "Full audit and mask check disagree")
                production_sum = float(table.loc[row.region_id, "sum"])
                independent_sum = verified["sum"]
                if independent_sum is None:
                    require(np.isnan(production_sum), "Missing-value sum changed")
                else:
                    require(np.isclose(production_sum, independent_sum, rtol=1e-12, atol=1e-8), "Full audit sum differs")
                by_region[row.region_id] = {
                    "region_id": row.region_id, "checked_pixels": pixels,
                    "boundary_ties": ties, "unexplained_differences": differences,
                    "independent_sum": independent_sum, "production_sum": production_sum,
                    "verification_origin": "separate full-region numerical audit plus fresh GDAL/Shapely pixel membership comparison",
                    "full_metric_audit_sha256": audit_sha,
                    "membership_extension_code_sha256": code_sha,
                }
                added.append(row.region_id)
        require(set(by_region) == set(regions), "Full checks still omit a region")
        return [by_region[region] for region in regions], added

    def preserve(path, relative):
        target = snapshots / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            require(target.read_bytes() == path.read_bytes(), "Existing snapshot differs; do not repeat an extension")
        else:
            target.write_bytes(path.read_bytes())
        return {"file": str(relative).replace("\\", "/"), "sha256": sha(target)}

    for source, receipt_sha in audit["annual_receipts_sha256"].items():
        path = args.build / "annual" / source / "validation.json"
        require(sha(path) == receipt_sha, "Annual receipt changed since complete audit")
        receipt = read(path)
        require("production_sampled_independent_checks" not in receipt, "Annual receipt already extended")
        panel_path = path.parent / f"{eid}.parquet"
        require(sha(panel_path) == receipt["panels_sha256"][eid], "Panel changed")
        table = pd.read_parquet(panel_path).set_index("region_id")
        original = receipt["independent_checks"]
        complete_checks, added = complete(original[eid], table, args.cache / "nightlights-extended/crops" / f"{source}.tif",
                                          {r: annual[(source, r)] for r in regions})
        snapshot = preserve(path, Path("annual") / f"{source}.json")
        receipt["production_sampled_independent_checks"] = original
        receipt["independent_checks"] = {eid: complete_checks}
        receipt["full_check_extension"] = {"separate_full_metric_audit_sha256": audit_sha, "code_sha256": code_sha,
                                           "original_sampled_validation": snapshot, "added_regions": added}
        write(path, receipt)
        require(sha(panel_path) == receipt["panels_sha256"][eid], "Panel bytes altered")
        output_records.append({"source": source, "original_validation": snapshot, "extended_validation_sha256": sha(path), "added_regions": added})

    path = args.build / "monthly-panels/validation.json"
    require(sha(path) == audit["monthly_receipt_sha256"], "Monthly receipt changed since complete audit")
    receipt = read(path)
    require("production_sampled_independent_checks" not in receipt, "Monthly receipt already extended")
    original = receipt["independent_checks"]
    snapshot = preserve(path, Path("monthly-validation.json"))
    completed = {}
    additions = {}
    month_sources = {s["month"]: s for s in receipt["sources"]}
    for period, existing in original.items():
        is_partial = period == "partial-year"
        product = "viirs-partial-2026" if is_partial else "viirs-monthly-2026"
        panel_path = path.parent / f"{eid}_{product}.parquet"
        require(sha(panel_path) == receipt["panels_sha256"][panel_path.name], "Monthly panel changed")
        table = pd.read_parquet(panel_path)
        if not is_partial:
            table = table.loc[table.month.eq(period)]
        # All ten monthly files use the same verified grid; the partial-year
        # composite shares that grid. Its values were separately audited.
        source = receipt["sources"][0] if is_partial else month_sources[period]
        checks, added = complete(existing[eid], table.set_index("region_id"),
                                 args.cache / "nightlights-extended/monthly" / source["file"],
                                 {r: monthly[(period, r)] for r in regions})
        completed[period] = {eid: checks}
        additions[period] = added
    receipt["production_sampled_independent_checks"] = original
    receipt["independent_checks"] = completed
    receipt["full_check_extension"] = {"separate_full_metric_audit_sha256": audit_sha, "code_sha256": code_sha,
                                       "original_sampled_validation": snapshot, "added_regions": additions}
    write(path, receipt)
    write(args.output, {
        "status": "full-region checks appended; original production sampling and all panel bytes preserved",
        "edition_id": eid, "prepared_geometry_sha256": sha(geometry),
        "full_metric_audit_sha256": audit_sha, "code_sha256": code_sha,
        "annual": output_records, "monthly_original_validation": snapshot,
        "monthly_extended_validation_sha256": sha(path), "monthly_added_regions": additions,
        "annual_polygon_checks": 115*len(frame), "monthly_and_partial_polygon_checks": 11*len(frame),
    })
    print(json.dumps({"edition": eid, "annual_checks": 115*len(frame), "monthly_checks": 11*len(frame), "panel_values_changed": False}))


if __name__ == "__main__":
    main()
