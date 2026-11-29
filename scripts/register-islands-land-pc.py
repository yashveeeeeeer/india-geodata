"""Register the checked current island land alternative without closing historical gaps."""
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
    evidence = ROOT / "data/electoral/historical-review/islands-land-2026"
    check = json.loads((args.release / "verification.json").read_text(encoding="utf-8"))
    assert check["publication_gate"] == "passed_for_approximate_research_use"
    assert check["packaging_code_sha256"] == digest(ROOT / "scripts/package-reviewed-pc-nightlights.py")
    assert check["independent_annual_polygon_checks"] == 230
    assert check["independent_monthly_and_partial_checks"] == 22
    for item in [*check["boundaries"], *check["files"]]:
        assert digest(args.release / item["file"]) == item["sha256"]
    entry = json.loads((args.build / "boundary-build.json").read_text(encoding="utf-8"))["edition"]
    eid = entry["id"]
    validation = {"features": 2, "unique_keys": 2, "invalid_geometries": 0,
                  "crs": "EPSG:4326", "duplicate_extra_rows": 0, "display_only_features": 0,
                  "identity_reference": 2004, "geometry_vintage": 2026,
                  "geometry_review": "passed_current_mapped_land_scope",
                  "exact_historical_coastline_verified": False,
                  "minor_island_inventory_complete": False, "overlap_square_metres": 0}
    public = {k: v for k, v in entry.items() if k not in ["prepared_file", "prepared_sha256", "available", "rows", "computed_regions", "bounds"]}
    public.update(license_url="https://opendatacommons.org/licenses/odbl/1-0/",
                  downloads=[{k: v for k, v in d.items() if k != "file"} for d in check["boundaries"]],
                  validation=validation,
                  review_url="https://github.com/yashveeeeeeer/india-geodata/tree/main/data/electoral/historical-review/islands-land-2026")
    for file in ["docs/electoral/editions.json", "docs/_data/electoral_editions.json"]:
        path = ROOT / file; data = json.loads(path.read_text(encoding="utf-8"))
        assert eid not in {x["id"] for x in data["editions"]}
        data["editions"].append(public); save(path, data)
    path = ROOT / "docs/electoral/validation.json"
    data = json.loads(path.read_text(encoding="utf-8")); data["editions"][eid] = validation; save(path, data)
    path = ROOT / "docs/nightlights/boundary-editions.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert eid not in {x["id"] for x in data["editions"]}
    data["editions"].append({**public, "available": True, "rows": 2, "computed_regions": 2,
                              "reused_regions": 0, "prepared_sha256": entry["prepared_sha256"]})
    save(path, data)
    path = ROOT / "docs/nightlights/downloads.json"
    data = json.loads(path.read_text(encoding="utf-8")); previous = list(data)
    assert len(previous) == 280 and not any(x.get("boundary_edition") == eid for x in data)
    data.extend(check["files"]); assert data[:len(previous)] == previous; save(path, data)
    shutil.copyfile(args.release / "verification.json", evidence / "verification.json")
    shutil.copyfile(args.release / "verification.json", ROOT / "docs/nightlights/islands-land-verification.json")
    coverage = pd.read_csv(ROOT / "data/electoral/historical-review/hardwar-2004/current-coverage.csv")
    select = coverage.state_code.isin(["U01", "U06"]) & coverage.pc_no.eq(1)
    assert select.sum() == 2 and coverage.loc[select, "replacement_edition"].isna().all()
    coverage.loc[select, "replacement_edition"] = eid
    coverage.loc[select, "coverage_status"] = "current_mapped_land_alternative_historical_coastline_unverified"
    assert coverage.replacement_edition.notna().sum() == 528
    coverage.to_csv(evidence / "current-coverage.csv", index=False, lineterminator="\n")
    path = ROOT / "data/electoral/historical-review/geographic-followup-2026-11/assessment.csv"
    data = pd.read_csv(path); select = data.state_code.isin(["U01", "U06"]) & data.pc_no.eq(1)
    assert select.sum() == 2
    data.loc[select, ["status", "edition", "reason", "required_work"]] = [
        "available_current_land_alternative", eid,
        "A separately checked 2026 OSM land footprint and matching nightlights are available. Existing source coordinates retained; Little Coco excluded. Minor islands incompletely mapped.",
        "Historical coastline and exhaustive minor-island coverage remain unresolved. Do not treat the current land alternative as an exact historical replacement."]
    data.to_csv(path, index=False, lineterminator="\n")
    print("Added two current land alternatives; historical coastline gaps remain open. Preserved280 previous downloads.")


if __name__ == "__main__":
    main()
