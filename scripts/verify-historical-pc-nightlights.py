#!/usr/bin/env python3
"""Check every reconstructed historical PC against its constituent prepared AC polygons."""

import argparse
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

from constituency_data import ROOT, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--parliamentary-source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    ac_path = args.geometry / "pre2008-ac.parquet"
    assembly = gpd.read_parquet(ac_path)
    parliamentary = gpd.read_parquet(args.parliamentary_source)
    membership_path = ROOT / "data/electoral/results/historical-pc-membership.csv"
    membership = pd.read_csv(membership_path)
    lookup = assembly.set_index("region_id").geometry
    assert len(parliamentary) == 338 and parliamentary.state_code.nunique() == 16
    assert not membership.duplicated(["state_code", "ac_no"]).any()
    checks = []
    for row in parliamentary.itertuples():
        members = membership.loc[(membership.state_code == row.state_code) & (membership.verified_pc_no == row.pc), "ac_no"]
        assert sorted(members) == sorted(map(int, row.assembly_numbers.split()))
        parts = [lookup[f"pre2008-ac:{row.state_code}:{int(number)}"] for number in members]
        reference = shapely.union_all(parts)
        difference = shapely.symmetric_difference(reference, row.geometry)
        assert difference.area <= 1e-10, (row.state_code, row.pc, difference.area)
        checks.append({"state_code": row.state_code, "pc_no": row.pc, "assembly_members": len(parts),
                       "topologically_equal": bool(reference.equals(row.geometry)),
                       "symmetric_difference_square_degrees": difference.area})
    report = {"checked_on": "2026-11-29", "code_sha256": digest(__file__),
              "assembly_geometry_sha256": digest(ac_path), "parliamentary_source_sha256": digest(args.parliamentary_source),
              "membership_sha256": digest(membership_path), "constituencies_checked": len(checks), "states": 16,
              "assembly_members_checked": sum(c["assembly_members"] for c in checks),
              "maximum_symmetric_difference_square_degrees": max(c["symmetric_difference_square_degrees"] for c in checks),
              "checks": checks}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(len(checks), "historical PC polygons matched their verified AC membership", flush=True)


if __name__ == "__main__":
    main()
