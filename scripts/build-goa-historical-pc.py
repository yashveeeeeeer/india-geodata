"""Reconstruct Goa's 2004 PC framework from existing taluka and island polygons."""
import argparse
import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

from constituency_data import ROOT, digest

EVIDENCE = ROOT / "data/electoral/historical-review/goa-2004"
EDITION = "historical-pc-goa-2004"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--existing-registry", type=Path, required=True)
    args = parser.parse_args()
    provenance = json.loads((EVIDENCE / "provenance.json").read_text(encoding="utf-8"))
    for filename, expected in provenance["inputs"].items():
        assert digest(EVIDENCE / filename) == expected["sha256"], filename
    source = gpd.read_parquet(EVIDENCE / "source-talukas.parquet")
    offshore = gpd.read_parquet(EVIDENCE / "source-offshore.parquet")
    membership = pd.read_csv(EVIDENCE / "membership.csv", dtype={"pc11_sd_id": str})
    assert len(source) == 11 and source.pc11_sd_id.is_unique
    assert set(membership.ac_no) == set(range(1, 41)) and membership.ac_no.is_unique
    assert set(membership.pc11_sd_id) == set(source.pc11_sd_id)
    assert source.is_valid.all() and offshore.is_valid.all()
    # Replace the joined Sao Jorge research outline with the existing coastal
    # polygons. The same subset also supplies the omitted Pequene island.
    mormugao_index = source.index[source.sd_name.eq("Mormugao")][0]
    parts = list(shapely.get_parts(source.loc[mormugao_index, "geometry"]))
    removed = [p for p in parts if p.bounds[2] < 73.8]
    assert len(parts) == 3 and len(removed) == 1
    source.loc[mormugao_index, "geometry"] = shapely.union_all(
        [p for p in parts if p not in removed] + offshore.geometry.tolist())
    records = []
    for pc, group in membership.groupby("pc_no"):
        selected = source[source.pc11_sd_id.isin(group.pc11_sd_id)]
        geometry = selected.geometry.union_all()
        records.append({"state_code": "S05", "state": "Goa", "pc_no": int(pc),
                        "pc_name": group.pc_name.iloc[0], "verified_election_year": 2004,
                        "delimitation_reference": "1976 order amended 31 January 1989",
                        "geometry_reference": "Census 2011 research talukas; coastal archive supplement",
                        "geometry_status": "approximate research reconstruction",
                        "fixed_boundary_series": True,
                        "source_taluka_ids": " ".join(sorted(selected.pc11_sd_id)),
                        "source_ac_numbers": " ".join(map(str, sorted(group.ac_no))),
                        "geometry": geometry})
    frame = gpd.GeoDataFrame(records, crs=4326)
    assert len(frame) == 2 and frame.is_valid.all() and not frame.is_empty.any()
    assert frame.geometry.iloc[0].intersection(frame.geometry.iloc[1]).area < 1e-12
    args.output.mkdir(parents=True, exist_ok=True)
    stem = "india-pc-goa-2004-research"
    frame.to_parquet(args.output / (stem + ".parquet"), index=False)
    frame.to_file(args.output / (stem + ".geojson"), driver="GeoJSON")
    spec = importlib.util.spec_from_file_location("prepare", ROOT / "scripts/prepare-nightlights-editions.py")
    prepare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prepare)
    entry = {"id": EDITION, "level": "PC", "region": "Goa",
             "label": "2004 reference -- Goa (2 PCs)",
             "vintage": "1989 delimitation framework, verified against the 2004 roster",
             "license": "CC BY-NC-SA 4.0; coastal supplement retains publisher CC0 terms",
             "source_url": "https://www.goaprintingpress.gov.in/downloads/8889/8889-43-SI-EOG-1.pdf",
             "caution": "Approximate research reconstruction from later taluka and shoreline data. Fixed boundaries, not historical coastline or certified survey."}
    prepared, _ = prepare.prepare(frame, entry, ["state_code", "pc_no"], "pc_name", "state")
    prepared["fixed_boundary_series"] = True
    prepared["verified_election_year"] = 2004
    prepared["geometry_status"] = "approximate research reconstruction"
    geometry = args.output / "geometry"
    geometry.mkdir(exist_ok=True)
    prepared.to_parquet(geometry / (EDITION + ".parquet"), index=False)
    entry.update(available=True, prepared_file=EDITION + ".parquet",
                 prepared_sha256=digest(geometry / (EDITION + ".parquet")),
                 rows=2, computed_regions=2, bounds=prepared.total_bounds.tolist())
    # Retain the completed national crop extent without rebuilding its editions.
    existing = json.loads(args.existing_registry.read_text(encoding="utf-8"))["editions"]
    for item in existing:
        item["reuse_original_level"] = "unchanged"
    registry = {"editions": [*existing, entry]}
    (geometry / "editions.json").write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
    monthly = args.output / "monthly-geometry"
    monthly.mkdir(exist_ok=True)
    prepared.to_parquet(monthly / entry["prepared_file"], index=False)
    (monthly / "editions.json").write_text(json.dumps({"editions": [entry]}, indent=2) + "\n", encoding="utf-8")
    receipt = {"checked_on": "2026-11-29", "code_sha256": digest(__file__),
               "provenance_sha256": digest(EVIDENCE / "provenance.json"),
               "boundary_files": {p.name: digest(p) for p in args.output.glob(stem + ".*")},
               "edition": entry, "publication_gate": "pending_independent_review"}
    (args.output / "boundary-build.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print("Prepared two Goa research PCs; independent review required.")


if __name__ == "__main__":
    main()
