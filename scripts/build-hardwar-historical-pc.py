"""Reuse the unchanged SHRUG district for the officially matched 2004 Hardwar PC."""
import argparse
import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

from constituency_data import ROOT, digest

EVIDENCE = ROOT / "data/electoral/historical-review/hardwar-2004"
EDITION = "historical-pc-hardwar-2004"
STEM = "india-pc-hardwar-2004-research"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--existing-registry", type=Path, required=True)
    args = parser.parse_args()
    provenance = json.loads((EVIDENCE / "provenance.json").read_text(encoding="utf-8"))
    for name, item in provenance["inputs"].items():
        assert digest(EVIDENCE / name) == item["sha256"], name
    membership = pd.read_csv(EVIDENCE / "membership.csv")
    assert digest(EVIDENCE / "membership.csv") == provenance["membership_sha256"]
    assert membership.ac_no.tolist() == list(range(19, 28))
    assert membership.pc_no.eq(5).all() and not membership.split_ac.any()
    source = gpd.read_parquet(EVIDENCE / "hardwar-source-district.parquet")
    assert len(source) == 1 and source.crs.equals(4326, ignore_axis_order=True)
    assert source.pc11_state_id.eq("05").all() and source.pc11_district_id.eq("068").all()
    assert source.is_valid.all() and not source.is_empty.any()
    frame = source.to_crs(4326).copy()
    frame["state_code"], frame["state"] = "S28", "Uttaranchal"
    frame["pc_no"], frame["pc_name"] = 5, "Hardwar"
    frame["verified_election_year"], frame["geometry_vintage"] = 2004, 2011
    frame["fixed_boundary_series"] = True
    frame["geometry_status"] = "later district research geometry; kilometre-scale uncertainty"
    frame["method"] = "Unchanged SHRUG district; official whole-district PC identity"
    assert frame.geometry.iloc[0].wkb == source.geometry.iloc[0].wkb
    args.output.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(args.output / (STEM + ".parquet"), index=False)
    frame.to_file(args.output / (STEM + ".geojson"), driver="GeoJSON")
    spec = importlib.util.spec_from_file_location("prepare", ROOT / "scripts/prepare-nightlights-editions.py")
    prepare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prepare)
    entry = {
        "id": EDITION, "level": "PC", "region": "Uttaranchal",
        "label": "2004 reference -- Hardwar research (1 PC)",
        "vintage": "2004 identity; unchanged 2011 district research geometry",
        "license": "CC BY-NC-SA 4.0; Development Data Lab SHRUG and Census of India",
        "source_url": provenance["inputs"]["hardwar-source-district.parquet"]["source_url"],
        "caution": "Later district footprint. Kilometre-scale map uncertainty; not a certified 2004 boundary or a seamless national partition.",
    }
    prepared, _ = prepare.prepare(frame, entry, ["state_code", "pc_no"], "pc_name", "state")
    for col in ["fixed_boundary_series", "verified_election_year", "geometry_status", "pc11_state_id", "pc11_district_id"]:
        prepared[col] = frame[col].iloc[0]
    geometry_dir = args.output / "geometry"
    geometry_dir.mkdir(exist_ok=True)
    prepared.to_parquet(geometry_dir / (EDITION + ".parquet"), index=False)
    entry.update(available=True, prepared_file=EDITION + ".parquet",
                 prepared_sha256=digest(geometry_dir / (EDITION + ".parquet")),
                 rows=1, computed_regions=1, bounds=prepared.total_bounds.tolist())
    existing = json.loads(args.existing_registry.read_text(encoding="utf-8"))["editions"]
    assert EDITION not in {row["id"] for row in existing}
    for item in existing:
        item["reuse_original_level"] = "unchanged"
    (geometry_dir / "editions.json").write_text(json.dumps({"editions": [*existing, entry]}, indent=2) + "\n")
    monthly = args.output / "monthly-geometry"
    monthly.mkdir(exist_ok=True)
    prepared.to_parquet(monthly / entry["prepared_file"], index=False)
    (monthly / "editions.json").write_text(json.dumps({"editions": [entry]}, indent=2) + "\n")
    receipt = {"checked_on": "2026-11-29", "code_sha256": digest(__file__),
               "provenance_sha256": digest(EVIDENCE / "provenance.json"),
               "boundary_files": {p.name: digest(p) for p in args.output.glob(STEM + ".*")},
               "edition": entry, "publication_gate": "pending_independent_review"}
    (args.output / "boundary-build.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
