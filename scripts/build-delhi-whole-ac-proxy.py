"""Reproduce Delhi's separate seven-seat whole-AC cartographic proxy.

This is a sensitivity geography, not a recovered 2004 boundary edition.
The source table has 57 whole ACs and 13 split ACs. The latter are assigned
wholly according to the historical map's dominant grouping, with every
omission exposed in the accompanying envelope layer and control report.

Usage:
  python scripts/build-delhi-whole-ac-proxy.py \
    --evidence /path/to/portable-proxy-evidence --output /path/to/rebuilt

Dependencies: geopandas, pandas, numpy, shapely, pyproj, pyarrow.
The evidence directory contains input-manifest.json, the unchanged corrected
Delhi AC subset, affine configuration, source-AC assignments, 42 control
definitions, frozen attributes and geometry commitments. It contains no
source map images, PDF copies or traced map vertices.

The fixed empirical affine uses an independent state outline; no locality
control was fitted. The original source datum is not thereby established.
Source rights remain component-specific. Credit Sandip Sukhtankar and Manasa
Patnam for the corrected AC source and retain the supplied source register.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely import affinity
from shapely.geometry import Point


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def verify_inputs(evidence: Path) -> dict:
    manifest = json.loads((evidence / "input-manifest.json").read_text(encoding="utf-8"))
    for item in manifest["files"]:
        path = (evidence / item["file"]).resolve()
        if not path.is_relative_to(evidence):
            raise ValueError(f"Evidence path escapes its directory: {item['file']}")
        if sha256(path) != item["sha256"]:
            raise ValueError(f"Evidence checksum mismatch: {item['file']}")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    evidence = args.evidence.resolve()
    output = args.output.resolve()
    if output == evidence or evidence.is_relative_to(output):
        raise ValueError("Use a separate output directory, outside the evidence inputs.")
    manifest = verify_inputs(evidence)
    output.mkdir(parents=True, exist_ok=True)

    config = json.loads((evidence / "affine-registration.json").read_text(encoding="utf-8"))
    assignments = pd.read_csv(evidence / "source-ac-assignment.csv")
    controls = pd.read_csv(evidence / "control-definitions.csv", keep_default_na=False)
    attributes = json.loads((evidence / "frozen-candidate-attributes.json").read_text(encoding="utf-8"))
    commitments = json.loads((evidence / "frozen-geometry-commitments.json").read_text(encoding="utf-8"))
    source = gpd.read_parquet(evidence / "corrected-delhi-ac.parquet")

    if len(source) != 70 or set(source.AC_NO.astype(int)) != set(range(1, 71)):
        raise ValueError("Expected exactly the 70 historical Delhi AC identities.")
    if len(assignments) != 70 or assignments.ac_no.duplicated().any():
        raise ValueError("Expected one assignment per AC.")
    if len(controls) != 42 or controls.control_id.duplicated().any():
        raise ValueError("Expected the frozen 42 independent control definitions.")
    assignment_by_ac = assignments.set_index("ac_no")
    for row in assignments.itertuples():
        legal_pcs = set(map(int, str(row.legal_pc_numbers).split(";")))
        if int(row.proxy_pc) not in legal_pcs:
            raise ValueError(f"Proxy PC is not a legal recipient of AC{row.ac_no}.")
        if bool(row.legal_split_unresolved) != (len(legal_pcs) > 1):
            raise ValueError(f"Incorrect split flag for AC{row.ac_no}.")
    split_ids = assignments.loc[assignments.legal_split_unresolved, "ac_no"].astype(int).tolist()
    if sorted(split_ids) != config["unresolved_split_ac_ids"]:
        raise ValueError("The frozen set of 13 omitted split ACs changed.")

    original = source.to_crs(config["working_crs"])
    matrix = np.asarray(config["matrix"], dtype=float)
    offset = np.asarray(config["offset"], dtype=float)
    coefficients = [*matrix[0], *matrix[1], *offset]
    registered = original.copy()
    registered.geometry = original.geometry.map(lambda geom: affinity.affine_transform(geom, coefficients))
    registered["AC_NO"] = registered.AC_NO.astype(int)
    registered["PC_NO"] = registered.AC_NO.map(assignment_by_ac.proxy_pc).astype(int)
    registered["legal_split_unresolved"] = registered.AC_NO.isin(split_ids)
    registered["assignment_basis"] = registered.AC_NO.map(assignment_by_ac.assignment_basis)

    records = []
    for attr in attributes:
        pc_no = int(attr["PC_NO"])
        records.append({**attr, "geometry": registered.loc[registered.PC_NO == pc_no].geometry.union_all()})
    candidate = gpd.GeoDataFrame(records, geometry="geometry", crs=config["working_crs"])
    candidate_wgs84 = candidate.to_crs(4326)
    geometry_hashes = []
    for row in candidate_wgs84.itertuples():
        geometry_hashes.append({"pc_no": int(row.PC_NO), "wkb_sha256": hashlib.sha256(row.geometry.wkb).hexdigest()})
    if geometry_hashes != commitments["geometry_wkb_sha256"]:
        raise ValueError("Reconstruction differs from the reviewed frozen geometry. Do not publish this output.")
    for flag in ["exact_historical_boundary_verified", "fine_polling_area_splits_verified", "source_datum_verified"]:
        if candidate[flag].any():
            raise ValueError(f"This cartographic proxy must keep {flag}=false.")

    uncertain = registered.loc[registered.legal_split_unresolved].copy()
    uncertain["role"] = "Conservative full-AC uncertainty envelope, not a measured error area"
    uncertain_wgs84 = uncertain.to_crs(4326)
    candidate_wgs84.to_parquet(output / "delhi-seven-whole-ac-proxy.parquet", index=False)
    candidate_wgs84.to_file(output / "delhi-seven-whole-ac-proxy.geojson", driver="GeoJSON")
    registered.to_crs(4326).to_parquet(output / "registered-source-acs.parquet", index=False)
    uncertain_wgs84.to_parquet(output / "unresolved-split-ac-envelopes.parquet", index=False)
    uncertain_wgs84.to_file(output / "unresolved-split-ac-envelopes.geojson", driver="GeoJSON")
    (output / "source-ac-assignment.csv").write_bytes((evidence / "source-ac-assignment.csv").read_bytes())

    transform = Transformer.from_crs(4326, config["working_crs"], always_xy=True)
    envelope = uncertain.geometry.union_all()
    checks = []
    for definition in controls.to_dict("records"):
        point = Point(transform.transform(float(definition["lon"]), float(definition["lat"])))
        expected = int(definition["expected_pc_no"])
        target = candidate.loc[candidate.PC_NO == expected].geometry.iloc[0]
        hits = candidate.loc[candidate.covers(point), "PC_NO"].astype(int).tolist()
        checks.append({
            **definition,
            "proxy_pc_hits": ";".join(map(str, hits)),
            "matches_expected_proxy": expected in hits,
            "distance_to_expected_proxy_m": float(target.distance(point)),
            "inside_omitted_split_ac_envelope": bool(envelope.covers(point)),
        })
    pd.DataFrame(checks).to_csv(output / "independent-place-controls.csv", index=False)
    failures = [row for row in checks if not row["matches_expected_proxy"]]
    if sorted(str(row["control_id"]) for row in failures) != ["120727", "120779", "120934"]:
        raise ValueError("The frozen adverse control results changed; independent review is required.")

    overlap = sum(
        candidate.geometry.iloc[i].intersection(candidate.geometry.iloc[j]).area
        for i in range(len(candidate)) for j in range(i)
    )
    union_difference = candidate.geometry.union_all().symmetric_difference(registered.geometry.union_all()).area
    if not candidate.is_valid.all() or candidate.is_empty.any() or overlap > 0.01 or union_difference > 0.01:
        raise ValueError("The seven-seat cartographic partition failed topology checks.")

    # This verifies storage roundtrips, not historical boundary accuracy.
    roundtrips = []
    for name, expected in [
        ("delhi-seven-whole-ac-proxy.parquet", candidate_wgs84),
        ("delhi-seven-whole-ac-proxy.geojson", candidate_wgs84),
        ("unresolved-split-ac-envelopes.parquet", uncertain_wgs84),
        ("unresolved-split-ac-envelopes.geojson", uncertain_wgs84),
    ]:
        loaded = gpd.read_parquet(output / name) if name.endswith(".parquet") else gpd.read_file(output / name)
        difference = sum(
            left.symmetric_difference(right).area
            for left, right in zip(expected.to_crs(config["working_crs"]).geometry, loaded.to_crs(config["working_crs"]).geometry, strict=True)
        )
        if difference > 0.01:
            raise ValueError(f"Geometry roundtrip changed {name}.")
        roundtrips.append({"file": name, "features": len(loaded), "symmetric_difference_m2": float(difference)})

    report = {
        "status": "REPRODUCED FROZEN CARTOGRAPHIC PROXY; NOT VERIFIED HISTORICAL BOUNDARIES",
        "features": len(candidate),
        "valid_features": int(candidate.is_valid.sum()),
        "pair_overlap_m2": float(overlap),
        "registered_ac_union_difference_m2": float(union_difference),
        "geometry_wkb_sha256": geometry_hashes,
        "whole_ac_legal_assignments": 57,
        "unresolved_split_ac_ids": sorted(split_ids),
        "full_split_ac_envelope_km2": float(envelope.area / 1e6),
        "envelope_limitation": "Conservative whole-AC omission regions, not actual error, confidence intervals or registration-error coverage. Sadar Bazar fails outside this envelope.",
        "independent_place_checks": {"total": len(checks), "matching": len(checks) - len(failures), "failed": failures},
        "place_check_limitation": "Broad, sometimes repeated locality labels; passing fraction is not a sampled estimate of geographic accuracy.",
        "registration": config,
        "roundtrips": roundtrips,
        "source_terms": manifest["source_terms"],
        "inputs": manifest["files"],
        "producer_script_sha256": sha256(Path(__file__)),
        "publication_scope": "Separate coherent seven-seat cartographic sensitivity edition. Preserve the previous Outer/East edition and its URLs. Do not mix its polygons or reuse its panels for this changed geometry.",
        "frozen_attributes_note": "The raw source candidate retains its pre-publication review_status. Publication preparation must describe the accepted limited cartographic scope and retain all false historical-verification flags.",
    }
    write_json(output / "reproduction-verification.json", report)
    files = sorted(path for path in output.iterdir() if path.is_file() and path.name != "checksums.sha256")
    (output / "checksums.sha256").write_text("".join(f"{sha256(path)}  {path.name}\n" for path in files), encoding="utf-8")
    print(json.dumps({"features": len(candidate), "matching_controls": 39, "failed_controls": 3, "unresolved_split_acs": 13, "geometry_matches_reviewed_candidate": True}))


if __name__ == "__main__":
    main()
