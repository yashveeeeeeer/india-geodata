#!/usr/bin/env python3
"""Install a completed extension's verified indexes and metadata into the website."""

import argparse
import importlib.util
import json
from pathlib import Path
import shutil

from constituency_data import ROOT, digest


def download_size(byte_count):
    """Keep decimal MB labels unless rounding would hide a nonempty file."""
    if byte_count < 1000:
        return f"{byte_count} B"
    if byte_count < 50_000:
        return f"{byte_count / 1000:.1f} KB"
    return f"{byte_count / 1e6:.1f} MB"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, required=True)
    args = parser.parse_args()
    audit = json.loads((args.release / "extension-validation.json").read_text())
    assert audit["publication_gate"] == "passed"
    assert audit["packaging_code_sha256"] == digest(ROOT / "scripts/package-nightlights-editions.py")
    files = json.loads((args.release / "downloads.json").read_text())
    assert len(files) == audit["total_data_files"]
    for record in json.loads((args.release / "extension-downloads.json").read_text()):
        assert digest(args.release / record["file"]) == record["sha256"]
    for filename in ("downloads.json", "original-downloads.json", "extension-downloads.json", "boundary-editions.json",
                     "extension-validation.json", "extension-annual-validation.json", "monthly-validation.json",
                     "historical-pc-geometry-check.json", "SHA256SUMS.txt"):
        shutil.copyfile(args.release / filename, ROOT / "docs/nightlights" / filename)
    metadata_path = ROOT / "data/remote-sensing/nightlights-boundaries/metadata.json"
    metadata = json.loads(metadata_path.read_text())
    metadata["description"] = "Original and harmonized nightlights by boundary version, plus monthly and partial-year VIIRS for January–October 2026."
    metadata["coverage"] = {"spatial": "India and state-specific editions; source coverage varies",
                            "temporal": "DMSP: 1992-2013; annual VIIRS: 2012-2025; monthly VIIRS: Jan-Oct 2026 (partial-year); Li: 1992-2024; Chen: 1992-2025",
                            "admin_level": "20 electoral editions and Census 2011 districts"}
    metadata["license"]["name"] = "Source-specific boundary and raster terms apply"
    metadata["storage"]["release_tag"] = "nightlights-editions-2026-11"
    metadata["build_script"] = "scripts/build-nightlights-editions.py"
    metadata["last_updated"] = "2026-11-29"
    metadata["guide_label"] = "Choose boundary & download"
    metadata["sources"] += [
        {"name": "Monthly VIIRS V1 vcmslcfg", "url": "https://eogdata.mines.edu/products/vnl/", "authority": "Earth Observation Group, Colorado School of Mines"},
        {"name": "Additional boundary editions and provenance", "url": "https://yashveeeeeeer.github.io/india-geodata/electoral/", "authority": "Per-edition sources and terms in the boundary index"}]
    # Repeated synchronization must not duplicate source entries.
    metadata["sources"] = list({source["name"]: source for source in metadata["sources"]}.values())
    metadata["files"] = []
    for record in files:
        tag = record["url"].split("/releases/download/", 1)[1].rsplit("/", 1)[0]
        metadata["files"].append({"filename": record["file"], "format": record["file"].rsplit(".", 1)[1],
                                  "size": download_size(record["bytes"]), "size_bytes": record["bytes"], "storage": "release",
                                  "release_tag": tag, "edition": record["boundary_edition"], "row_count": record["rows"],
                                  "description": record["boundary_edition"] + ": " + record["product"], "sha256": record["sha256"]})
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    spec = importlib.util.spec_from_file_location("catalog", ROOT / "scripts/generate-catalog.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    catalog_path = ROOT / "docs/_data/catalog.yml"
    catalog = module.yaml.safe_load(catalog_path.read_text(encoding="utf-8"))
    replacement = module.process_metadata_file(str(metadata_path), str(ROOT))
    assert len(replacement["files"]) == len(files)
    for item in replacement["files"]:
        assert item["download_url"] == next(f["url"] for f in files if f["file"] == item["name"])
    matches = [i for i, entry in enumerate(catalog) if entry["name"] == "nightlights-boundaries"]
    assert len(matches) == 1
    catalog[matches[0]] = replacement
    catalog_path.write_text(module.yaml.dump(catalog, default_flow_style=False, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(len(files), "verified download choices installed", flush=True)


if __name__ == "__main__":
    main()
