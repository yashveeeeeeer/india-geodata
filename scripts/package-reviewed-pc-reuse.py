"""Package a reviewed subset without changing geometry or measured source values."""
import argparse
import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

from constituency_data import ROOT, digest


def load_script(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--release-url", required=True)
    args = parser.parse_args()
    evidence = args.evidence.resolve()
    provenance = json.loads((evidence / "provenance.json").read_text(encoding="utf-8"))
    mapping = pd.read_csv(evidence / "reuse-mapping.csv", keep_default_na=False)
    assert digest(evidence / "reuse-mapping.csv") == provenance["mapping_sha256"]
    retained = load_script("retained", "build-retained-historical-pc.py")
    package = load_script("package", "package-nightlights-editions.py")

    def subset(source):
        result = retained.subset(source, mapping)
        result["boundary_edition"] = provenance["edition"]
        return result

    source_path = args.cache / "boundary-nightlights/geometry/pc_boundaries.parquet"
    assert digest(source_path) == provenance["prepared_pc_sha256"]
    frame = gpd.read_parquet(source_path)
    result = gpd.GeoDataFrame(subset(frame), geometry="geometry", crs=frame.crs)
    count = provenance["seat_count"]
    assert len(result) == count and result.geometry.is_valid.all()
    assert result.region_id.is_unique and not result.geometry.is_empty.any()
    args.output.mkdir(parents=True, exist_ok=True)
    stem = provenance["boundary_stem"]
    result.to_parquet(args.output / (stem + ".parquet"), index=False)
    result.to_file(args.output / (stem + ".geojson"), driver="GeoJSON")
    boundary_files = [{"file": path.name, "bytes": path.stat().st_size, "sha256": digest(path),
                       "url": args.release_url + "/" + path.name,
                       "format": "GeoParquet" if path.suffix == ".parquet" else "GeoJSON"}
                      for path in sorted(args.output.glob(stem + ".*"))]
    files, reused = [], []
    for record in provenance["source_panels"]:
        path = args.cache / record["cache_path"]
        assert digest(path) == record["sha256"], path
        target = subset(pd.read_parquet(path))
        product = record["product"]
        expected = {"dmsp": 34, "viirs": 14, "harmonized": 34,
                    "viirs-monthly-2026": 10, "viirs-partial-2026": 1}[product]
        assert len(target) == count * expected
        keys = ["region_id", "year"] + (["satellite"] if product == "dmsp" else [])
        if product == "viirs-monthly-2026":
            keys.append("month")
        assert not target.duplicated(keys).any()
        files += package.write_panel(target.sort_values(keys), {"id": provenance["edition"], "level": "PC"},
                                     product, args.output, args.release_url)
        reused.append({**record, "reused_rows": len(target)})
    receipt = {"checked_on": provenance["checked_on"], "publication_gate": "pending_independent_verification",
               "code_sha256": digest(__file__), "subset_code_sha256": digest(ROOT / "scripts/build-retained-historical-pc.py"),
               "provenance_sha256": digest(evidence / "provenance.json"), "geometry_reuses": count,
               "new_geometry_calculations": 0, "new_panel_calculations": 0,
               "boundary_files": boundary_files, "source_panels": reused, "files": files}
    (args.output / "build.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    (args.output / "downloads.json").write_text(json.dumps(files, indent=2) + "\n", encoding="utf-8")
    print(f"Prepared {count} unchanged polygons and 10 panel files; independent verification required.")


if __name__ == "__main__":
    main()
