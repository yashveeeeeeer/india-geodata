"""Append the independently checked Hardwar edition while preserving existing URLs."""
import argparse
import json
from pathlib import Path
import shutil

import pandas as pd

from constituency_data import ROOT, digest


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--release", type=Path, required=True)
    args = parser.parse_args()
    evidence = ROOT / "data/electoral/historical-review/hardwar-2004"
    check = json.loads((args.release / "verification.json").read_text(encoding="utf-8"))
    assert check["publication_gate"] == "passed_for_approximate_research_use"
    assert check["packaging_code_sha256"] == digest(ROOT / "scripts/package-hardwar-historical-nightlights.py")
    assert check["independent_annual_polygon_checks"] == 115
    assert check["independent_monthly_and_partial_checks"] == 11
    for item in [*check["boundaries"], *check["files"]]:
        assert digest(args.release / item["file"]) == item["sha256"]
    entry = json.loads((args.build / "boundary-build.json").read_text(encoding="utf-8"))["edition"]
    eid = entry["id"]
    validation = {"features": 1, "unique_keys": 1, "invalid_geometries": 0,
                  "crs": "EPSG:4326", "duplicate_extra_rows": 0, "display_only_features": 0,
                  "verified_election_year": 2004, "geometry_vintage": 2011,
                  "geometry_review": "passed_research_screening", "overlap_square_metres": 0}
    public = {k: v for k, v in entry.items() if k not in ["prepared_file", "prepared_sha256", "available", "rows", "computed_regions", "bounds"]}
    public.update(license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
                  downloads=[{k: v for k, v in d.items() if k != "file"} for d in check["boundaries"]],
                  validation=validation,
                  review_url="https://github.com/yashveeeeeeer/india-geodata/tree/main/data/electoral/historical-review/hardwar-2004")
    for file in ["docs/electoral/editions.json", "docs/_data/electoral_editions.json"]:
        path = ROOT / file
        data = json.loads(path.read_text(encoding="utf-8"))
        assert eid not in {x["id"] for x in data["editions"]}
        for previous in data["editions"]:
            if previous["id"] == "eci-archive-pc":
                previous["details"] = previous["details"].replace(
                    "Research alternatives cover 524 of the 543 seats in the 2004 roster: 514 reconstructed and 10 retained-framework polygons.",
                    "Research alternatives cover 526 of the 543 seats in the 2004 roster: 516 reconstructed and 10 retained-framework polygons. Later source geometry and positional limits are documented per edition.")
        data["editions"].append(public)
        save(path, data)
    path = ROOT / "docs/electoral/validation.json"
    data = json.loads(path.read_text(encoding="utf-8")); data["editions"][eid] = validation; save(path, data)
    path = ROOT / "docs/nightlights/boundary-editions.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert eid not in {x["id"] for x in data["editions"]}
    data["editions"].append({**public, "available": True, "rows": 1, "computed_regions": 1,
                              "reused_regions": 0, "prepared_sha256": entry["prepared_sha256"]})
    save(path, data)
    path = ROOT / "docs/nightlights/downloads.json"
    data = json.loads(path.read_text(encoding="utf-8")); previous = list(data)
    assert not any(x.get("boundary_edition") == eid for x in data)
    data.extend(check["files"])
    assert data[:len(previous)] == previous
    save(path, data)
    shutil.copyfile(args.release / "verification.json", evidence / "verification.json")
    shutil.copyfile(args.release / "verification.json", ROOT / "docs/nightlights/hardwar-verification.json")
    coverage = pd.read_csv(ROOT / "data/electoral/historical-review/daman-diu-2004/current-coverage.csv")
    select = coverage.state_code.eq("S28") & coverage.pc_no.eq(5)
    assert select.sum() == 1 and coverage.loc[select, "replacement_edition"].isna().all()
    coverage.loc[select, "replacement_edition"] = eid
    coverage.loc[select, "coverage_status"] = "same_seat_reconstructed_approximate"
    assert coverage.replacement_edition.notna().sum() == 526
    coverage.to_csv(evidence / "current-coverage.csv", index=False, lineterminator="\n")
    path = ROOT / "data/electoral/historical-review/geographic-followup-2026-11/assessment.csv"
    data = pd.read_csv(path)
    select = data.state_code.eq("S28") & data.pc_no.eq(5)
    assert select.sum() == 1
    data.loc[select, ["status", "edition", "reason", "required_work"]] = [
        "passed_research_screening", eid,
        "Official district and PC lists both contain AC19-27; Census records unchanged district jurisdiction 2001-2011. Existing SHRUG district geometry passes broad map and SOI checks.",
        "Use the separate Hardwar research edition and measured kilometre-scale limits. Exact historical river boundaries and seamless national topology remain unestablished."]
    data.to_csv(path, index=False, lineterminator="\n")
    print(f"Added {eid}; preserved {len(previous)} previous nightlights downloads.")


if __name__ == "__main__":
    main()
