"""Package reviewed historical identities using unchanged published geometry and statistics."""
import argparse
import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

from constituency_data import ROOT, digest

EDITION = "historical-pc-retained-2004"
ADDED = ["reused_from_region_id", "geometry_source_edition", "geometry_source_reference_year",
         "verified_election_year", "historical_state_code", "historical_pc_no", "historical_pc_name",
         "fixed_boundary_series"]


def subset(frame, mapping):
    """Keep every measured value and source flag unchanged; add explicit historical identity."""
    if not mapping.reused_from_region_id.is_unique or not mapping.region_id.is_unique:
        raise ValueError("Duplicate reuse identity")
    source = frame[frame.region_id.isin(mapping.reused_from_region_id)].copy()
    if set(source.region_id) != set(mapping.reused_from_region_id):
        raise ValueError("Missing source constituency")
    source = source.rename(columns={"region_id": "reused_from_region_id",
                                    "boundary_edition": "geometry_source_edition"})
    result = source.merge(mapping, on="reused_from_region_id", validate="many_to_one")
    result["boundary_edition"] = EDITION
    result["geometry_source_reference_year"] = 2019
    result["verified_election_year"] = 2004
    result["fixed_boundary_series"] = True
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--release-url", required=True)
    args = parser.parse_args()
    evidence = ROOT / "data/electoral/historical-review/remaining-31"
    provenance = json.loads((evidence / "provenance.json").read_text(encoding="utf-8"))
    mapping = pd.read_csv(evidence / "reuse-mapping.csv", keep_default_na=False)
    assert digest(evidence / "reuse-mapping.csv") == provenance["mapping_sha256"]
    source_path = args.cache / "boundary-nightlights/geometry/pc_boundaries.parquet"
    assert digest(source_path) == provenance["prepared_pc_sha256"]
    frame = gpd.read_parquet(source_path)
    result = gpd.GeoDataFrame(subset(frame, mapping), geometry="geometry", crs=frame.crs)
    assert len(result) == 7 and result.geometry.is_valid.all() and not result.geometry.is_empty.any()
    args.output.mkdir(parents=True, exist_ok=True)
    stem = "india-pc-historical-retained-2004"
    result.to_parquet(args.output / (stem + ".parquet"), index=False)
    result.to_file(args.output / (stem + ".geojson"), driver="GeoJSON")
    boundary_files = [{"file": p.name, "bytes": p.stat().st_size, "sha256": digest(p),
                       "url": args.release_url + "/" + p.name,
                       "format": "GeoParquet" if p.suffix == ".parquet" else "GeoJSON"}
                      for p in sorted(args.output.glob(stem + ".*"))]
    spec = importlib.util.spec_from_file_location("package", ROOT / "scripts/package-nightlights-editions.py")
    package = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(package)
    edition = {"id": EDITION, "level": "PC"}
    files, reused = [], []
    for record in provenance["source_panels"]:
        path = args.cache / record["cache_path"]
        assert digest(path) == record["sha256"], path
        table = pd.read_parquet(path)
        target = subset(table, mapping)
        product = record["product"]
        expected = {"dmsp": 34, "viirs": 14, "harmonized": 34,
                    "viirs-monthly-2026": 10, "viirs-partial-2026": 1}[product]
        assert len(target) == 7 * expected
        keys = ["region_id", "year"] + (["satellite"] if product == "dmsp" else [])
        if product == "viirs-monthly-2026":
            keys.append("month")
        assert not target.duplicated(keys).any()
        files += package.write_panel(target.sort_values(keys), edition, product, args.output, args.release_url)
        reused.append({**record, "reused_rows": len(target)})
    receipt = {"checked_on": "2026-11-29", "publication_gate": "pending_independent_verification",
               "code_sha256": digest(__file__), "provenance_sha256": digest(evidence / "provenance.json"),
               "geometry_reuses": 7, "new_geometry_calculations": 0, "new_panel_calculations": 0,
               "boundary_files": boundary_files, "source_panels": reused, "files": files}
    (args.output / "retained-build.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    (args.output / "retained-downloads.json").write_text(json.dumps(files, indent=2) + "\n", encoding="utf-8")
    print("Prepared 7 unchanged polygons and 10 panel files; independent verification required.")


if __name__ == "__main__":
    main()
