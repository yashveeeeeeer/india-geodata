#!/usr/bin/env python3
"""Build an area crosswalk or apply it to additive Census 2011 district totals.

Weights describe polygon overlap, not population or observed AC statistics.
Rates must be calculated from separately allocated numerators and denominators.
"""

import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely


STATE_ALIASES = {"arunanchal pradesh": "arunachal pradesh", "odisha": "orissa",
                 "nct of delhi": "delhi"}


def state_key(name):
    key = name.strip().casefold()
    return STATE_ALIASES.get(key, key)


def build_crosswalk(districts, acs):
    """Allocate only land covered by exactly one target AC; preserve residuals."""
    districts = districts.to_crs(6933).reset_index(drop=True)
    acs = acs.loc[~acs.status.str.startswith("excluded")].to_crs(6933).reset_index(drop=True)
    geometries = acs.geometry.to_numpy()
    tree = shapely.STRtree(geometries)
    pairs = tree.query(geometries, predicate="intersects")
    left, right = pairs[:, pairs[0] < pairs[1]]
    overlaps = shapely.intersection(geometries[left], geometries[right])
    positive = shapely.area(overlaps) > 0
    ambiguous = shapely.union_all(overlaps[positive])
    exclusive = geometries.copy()
    by_target = {}
    for i, j, overlap in zip(left[positive], right[positive], overlaps[positive]):
        by_target.setdefault(i, []).append(overlap)
        by_target.setdefault(j, []).append(overlap)
    for i, parts in by_target.items():
        exclusive[i] = geometries[i].difference(shapely.union_all(parts))
    tree = shapely.STRtree(exclusive)
    rows, coverage = [], []
    for district in districts.itertuples():
        geometry = district.geometry
        candidates = tree.query(geometry, predicate="intersects")
        parts = shapely.intersection(exclusive[candidates], geometry)
        areas = shapely.area(parts)
        same_state = np.array([state_key(acs.iloc[i].state_name) == state_key(district.state_name)
                               for i in candidates], dtype=bool)
        usable_source = str(district.source_id) != "0"
        allowed = same_state & usable_source
        allocated = float(areas[allowed].sum())
        cross_state_area = float(areas[~same_state].sum())
        excluded_source_area = float(areas[same_state].sum()) if not usable_source else 0.0
        ambiguous_area = geometry.intersection(ambiguous).area
        uncovered = geometry.area - allocated - ambiguous_area - cross_state_area - excluded_source_area
        # Floating-point geometry arithmetic may produce sub-square-metre residuals.
        if uncovered < -max(1.0, geometry.area * 1e-9):
            raise ValueError(f"Overlap accounting failed for {district.region_id}: {uncovered}")
        for candidate, area in zip(candidates[allowed], areas[allowed]):
            if area <= 0:
                continue
            target = acs.iloc[candidate]
            rows.append({"district_id": district.source_id, "district_name": district.region_name,
                         "district_state": district.state_name, "ac_id": target.region_id,
                         "ac_name": target.region_name, "ac_state": target.state_name,
                         "district_edition": district.boundary_edition,
                         "ac_edition": target.boundary_edition,
                         "intersection_km2": area / 1e6, "district_area_km2": geometry.area / 1e6,
                         "area_weight": area / geometry.area})
        coverage.append({"district_id": district.source_id, "district_name": district.region_name,
                         "allocated_share": allocated / geometry.area,
                         "ambiguous_share": ambiguous_area / geometry.area,
                         "cross_state_share": cross_state_area / geometry.area,
                         "excluded_source_share": excluded_source_area / geometry.area,
                         "uncovered_share": max(0.0, uncovered) / geometry.area,
                         "residual_share": max(0.0, 1-allocated / geometry.area)})
    crosswalk = pd.DataFrame(rows, columns=["district_id", "district_name", "district_state", "ac_id",
                                           "ac_name", "ac_state", "district_edition", "ac_edition",
                                           "intersection_km2", "district_area_km2", "area_weight"])
    coverage = pd.DataFrame(coverage)
    assert not crosswalk.duplicated(["district_id", "ac_id"]).any()
    assert crosswalk.area_weight.between(0, 1+1e-9).all()
    assert np.allclose(coverage.allocated_share + coverage.residual_share, 1, atol=1e-9)
    audit = {"method": "exclusive area intersection / whole source district area", "area_crs": "EPSG:6933",
             "target_pair_overlaps": int(positive.sum()), "ambiguous_area_km2": ambiguous.area / 1e6,
             "districts": len(districts), "mapped_target_acs": len(acs), "crosswalk_rows": len(crosswalk),
             "districts_below_99pct_coverage": int((coverage.allocated_share < .99).sum()),
             "minimum_allocated_share": float(coverage.allocated_share.min()),
             "state_aliases": STATE_ALIASES,
             "cross_state_area_km2": float(sum(districts.area.to_numpy() * coverage.cross_state_share.to_numpy()) / 1e6),
             "max_conservation_error": float(abs(coverage.allocated_share + coverage.residual_share - 1).max())}
    return crosswalk, coverage, audit


def allocate(values, crosswalk, coverage, value_column):
    values = values.copy()
    for frame in (values, crosswalk, coverage):
        frame["district_id"] = frame.district_id.astype(str).str.lstrip("0").replace("", "0")
    if values.district_id.duplicated().any():
        raise ValueError("Input needs one row per district. Run each year separately.")
    if values[value_column].isna().any() or not np.isfinite(values[value_column]).all():
        raise ValueError("Null and non-finite district values are not zeros.")
    unknown = set(values.district_id) - set(coverage.district_id)
    if unknown or "0" in set(values.district_id):
        raise ValueError(f"Require Census 2011 district IDs, excluding unassigned code 0: {unknown}")
    joined = crosswalk.merge(values[["district_id", value_column]], on="district_id", how="left", validate="many_to_one")
    joined["allocated_value"] = joined.area_weight * joined[value_column]
    grouped = joined.groupby("ac_id", sort=True)
    result = grouped.agg(ac_name=("ac_name", "first"), ac_state=("ac_state", "first"),
                         source_districts_required=("district_id", "size"),
                         source_districts_provided=(value_column, "count"))
    result["allocated_from_available_districts"] = grouped.allocated_value.sum(min_count=1)
    result["input_complete"] = result.source_districts_required == result.source_districts_provided
    result["estimate"] = result.allocated_from_available_districts.where(result.input_complete)
    residual = values.merge(coverage, on="district_id", validate="one_to_one")
    residual["unallocated_value"] = residual[value_column] * residual.residual_share
    total = float(values[value_column].sum())
    allocated = float(joined.allocated_value.sum())
    unallocated = float(residual.unallocated_value.sum())
    assert np.isclose(total, allocated + unallocated, rtol=1e-9, atol=1e-8)
    audit = {"source_total": total, "allocated_total": allocated, "unallocated_total": unallocated,
             "conservation_error": total - allocated - unallocated,
             "acs_with_complete_input": int(result.input_complete.sum()),
             "acs_with_incomplete_input": int((~result.input_complete).sum()),
             "warning": "Area allocation assumes uniform density within each source district; these are estimates."}
    return result.reset_index(), residual, audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build")
    build.add_argument("--geometry", type=Path, required=True)
    build.add_argument("--output", type=Path, required=True)
    apply = commands.add_parser("apply")
    apply.add_argument("--input", type=Path, required=True)
    apply.add_argument("--crosswalk", type=Path, required=True)
    apply.add_argument("--coverage", type=Path, required=True)
    apply.add_argument("--value", required=True)
    apply.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.command == "build":
        a, b, audit = build_crosswalk(gpd.read_parquet(args.geometry / "district_boundaries.parquet"),
                                     gpd.read_parquet(args.geometry / "ac_boundaries.parquet"))
        names = ("district_to_ac_area_crosswalk", "district_coverage")
    else:
        a, b, audit = allocate(pd.read_csv(args.input, dtype={"district_id": str}),
                               pd.read_csv(args.crosswalk, dtype={"district_id": str}),
                               pd.read_csv(args.coverage, dtype={"district_id": str}), args.value)
        names = ("ac_estimates", "unallocated_district_values")
    for table, name in zip((a, b), names):
        table.to_csv(args.output / f"{name}.csv", index=False)
        table.to_parquet(args.output / f"{name}.parquet", index=False)
    (args.output / "validation.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
