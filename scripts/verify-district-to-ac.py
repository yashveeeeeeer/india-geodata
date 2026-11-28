#!/usr/bin/env python3
"""Check a saved crosswalk against source geometry and a labelled synthetic input."""

import argparse
import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from constituency_data import ROOT, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--crosswalk", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location("allocation", ROOT / "scripts/district-to-ac.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    weights = pd.read_csv(args.crosswalk / "district_to_ac_area_crosswalk.csv", dtype={"district_id": str})
    coverage = pd.read_csv(args.crosswalk / "district_coverage.csv", dtype={"district_id": str})
    districts = gpd.read_parquet(args.geometry / "district_boundaries.parquet").to_crs(6933).set_index("source_id")
    acs = gpd.read_parquet(args.geometry / "ac_boundaries.parquet").to_crs(6933)
    acs = acs.loc[~acs.status.str.startswith("excluded")].set_index("region_id")
    assert not weights.duplicated(["district_id", "ac_id"]).any()
    assert weights.area_weight.between(0, 1 + 1e-9).all()
    assert "0" not in set(weights.district_id)
    assert set(weights.ac_id) <= set(acs.index)
    assert (weights.district_state.map(module.state_key) == weights.ac_state.map(module.state_key)).all()
    sums = weights.groupby("district_id").area_weight.sum().reindex(coverage.district_id, fill_value=0)
    assert np.allclose(sums, coverage.allocated_share, atol=1e-9, rtol=1e-9)
    assert np.allclose(coverage[["allocated_share", "ambiguous_share", "cross_state_share",
                                 "excluded_source_share", "uncovered_share"]].sum(axis=1), 1, atol=1e-9)

    # Alternate construction: clip the candidate to the district first, then
    # subtract every competing AC. The builder removes overlaps before clipping.
    geometry = acs.geometry.to_numpy()
    tree = shapely.STRtree(geometry)
    positions = sorted(set(np.linspace(0, len(weights)-1, 25, dtype=int).tolist()
                           + weights.area_weight.nsmallest(5).index.tolist()
                           + weights.area_weight.nlargest(5).index.tolist()))
    checks = []
    for row in weights.iloc[positions].itertuples():
        district = districts.loc[row.district_id].geometry
        target_pos = acs.index.get_loc(row.ac_id)
        clipped = district.intersection(geometry[target_pos])
        competitors = tree.query(clipped, predicate="intersects")
        competitors = competitors[competitors != target_pos]
        if len(competitors):
            clipped = clipped.difference(shapely.union_all(geometry[competitors]))
        calculated = clipped.area / district.area
        error = abs(calculated - row.area_weight)
        assert error <= 1e-9, (row.district_id, row.ac_id, error)
        checks.append({"district_id": row.district_id, "ac_id": row.ac_id, "absolute_weight_error": error})

    # These numbers test conservation only. They are not population observations.
    example = pd.DataFrame({"district_id": coverage.loc[coverage.district_id != "0", "district_id"]})
    example["synthetic_total"] = example.district_id.astype(int) * 100 + 1
    example.to_csv(args.output / "synthetic_district_totals.csv", index=False)
    estimates, residual, allocation_check = module.allocate(example, weights.copy(), coverage.copy(), "synthetic_total")
    estimates.to_csv(args.output / "synthetic_ac_estimates.csv", index=False)
    residual.to_csv(args.output / "synthetic_unallocated_values.csv", index=False)
    audit = {"crosswalk_rows": len(weights), "targets_with_intersections": int(weights.ac_id.nunique()),
             "targets_without_intersections": sorted(set(acs.index) - set(weights.ac_id)),
             "alternate_geometry_checks": checks, "synthetic_conservation_check": allocation_check,
             "limitations": "Alternate intersection order uses the same GEOS geometry engine. This checks implementation consistency, not positional accuracy or empirical accuracy of AC estimates.",
             "code_sha256": {p.name: digest(p) for p in (Path(__file__), ROOT / "scripts/district-to-ac.py")},
             "input_sha256": {p.name: digest(p) for p in [
                 args.geometry / "district_boundaries.parquet", args.geometry / "ac_boundaries.parquet",
                 args.crosswalk / "district_to_ac_area_crosswalk.csv", args.crosswalk / "district_coverage.csv"]}}
    (args.output / "verification.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"geometry_checks": len(checks), "targets": weights.ac_id.nunique(),
                      "max_weight_error": max(c["absolute_weight_error"] for c in checks),
                      "conservation_error": allocation_check["conservation_error"]}))


if __name__ == "__main__":
    main()
