"""Audit existing western PC source candidates without changing any geometry.

This checks reuse and gross placement. It cannot certify historical perimeters.
Inputs stay local; the output contains measurements and source hashes only.
"""

import argparse
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("soi-candidates", "partial-pair", "forest", "wards", "crosswalk", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    inputs = {key: getattr(args, key) for key in
              ("soi_candidates", "partial_pair", "forest", "wards", "crosswalk")}
    hashes = {key: {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
              for key, path in inputs.items()}
    soi = gpd.read_parquet(args.soi_candidates).to_crs(4326)
    pair = gpd.read_parquet(args.partial_pair).to_crs(4326).set_index("pc_no")
    assert set(pair.index) == {1, 2}
    assert pair.geometry.is_valid.all()
    projected = pair.to_crs(32644)
    crosswalk = pd.read_csv(args.crosswalk, dtype=str)
    rows = []
    identities = [(4690, "00244500", "Bela"), (4688, "00245000", "Khurur / Khurar"),
                  (4940, "00245100", "Saur Urmola / Umraula Saur")]
    for object_id, code, name in identities:
        match = soi.loc[soi.OBJECTID == object_id]
        old = crosswalk.loc[crosswalk.code2001 == code]
        assert len(match) == len(old) == 1
        assert old.iloc[0].origin_prefix == "02"
        geometry = match.geometry.iloc[0]
        assert geometry.is_valid and not geometry.is_empty
        meters = match.to_crs(32644).geometry.iloc[0]
        outside = meters.difference(projected.loc[2].geometry).area
        pc1_overlap = meters.intersection(projected.loc[1].geometry).area
        # Read original geographic coordinates separately from area operations.
        geographic_outside = geometry.difference(pair.loc[2].geometry).area
        assert outside < 0.1 and pc1_overlap < 0.1 and geographic_outside < 1e-10
        rows.append({"name": name, "soi_objectid": object_id, "code2001": code,
                     "code1991": old.iloc[0].code1991_raw,
                     "source_name": match.iloc[0].VILLAGE_C,
                     "area_km2": meters.area / 1e6,
                     "outside_existing_garhwal_m2": outside,
                     "overlap_existing_tehri_m2": pc1_overlap,
                     "outside_existing_garhwal_square_degrees": geographic_outside,
                     "historical_perimeter_verified": False,
                     "action": "retain as a candidate identity match; no geometry change"})
    forest = gpd.read_parquet(args.forest).to_crs(32644)
    assert len(forest) == 8 and forest.is_valid.all()
    northern = forest.loc[forest.pc11_tv_id == "042741"]
    assert len(northern) == 1
    wards = gpd.read_parquet(args.wards).to_crs(32644)
    assert len(wards) == 60 and wards.is_valid.all()
    result = {
        "review_date": "2026-11-29",
        "scope": "Existing-source checks for the two unpublished historical western PCs",
        "measurement_crs": "EPSG:32644",
        "inputs": hashes,
        "village_candidates": rows,
        "village_candidate_total_km2": sum(row["area_km2"] for row in rows),
        "unknown_forest_source_polygon_count": len(forest),
        "unknown_forest_source_union_km2": forest.geometry.union_all().area / 1e6,
        "agastyamuni_p1_source_polygon_km2": northern.geometry.iloc[0].area / 1e6,
        "forest_scope": "Source polygon areas are not bounds on historical uncertainty; compare the complete forest on the official Jakholi map.",
        "dehradun_source_ward_count": len(wards),
        "dehradun_source_ward_union_km2": wards.geometry.union_all().area / 1e6,
        "dehradun_1971_reported_municipal_area_km2": 31.08,
        "dehradun_historical_perimeter_verified": False,
        "complete_pc_publication_gate": {"Tehri Garhwal": False, "Garhwal": False},
        "boundary_files_modified": False,
        "nightlights_calculated": False,
        "decision": "No complete historical boundary or matching panel approved by these checks."
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"candidate_villages": len(rows), "geometry_changes": 0,
                      "complete_pc_publication_gate": result["complete_pc_publication_gate"]}))


if __name__ == "__main__":
    main()
