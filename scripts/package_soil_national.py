#!/usr/bin/env python3
"""Register verified national soil rasters and create their release checksums."""

import argparse
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import yaml

import soil_bulk_density as soil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    directory = root/"data/environment/soil-bulk-density"
    manifest = json.loads((output/"build-manifest.json").read_text(encoding="utf-8"))
    verification = json.loads((output/"national-verification.json").read_text(encoding="utf-8"))
    assert verification["passed"] and len(verification["files"]) == 6
    remote = subprocess.check_output(["git", "remote", "get-url", "origin"], cwd=root, text=True).strip()
    repository = remote.removesuffix(".git").removeprefix("https://github.com/")
    assert repository == "yashveeeeeeer/india-geodata"
    tag = "soil-bulk-density-india-2026-11-29"
    base = f"https://github.com/{repository}/releases/download/{tag}/"
    files, assets = [], []
    for record, check in zip(manifest["outputs"], verification["files"]):
        path = output/record["file"]
        assert path.name == check["file"]
        assert soil.sha256(path) == record["sha256"] == check["sha256"]
        assert path.stat().st_size == record["bytes"] == check["bytes"]
        label = record["depth"].removesuffix("cm") + " cm"
        files.append(dict(filename=path.name, depth=record["depth"], label=label,
                          format="geotiff", storage="release", size_bytes=path.stat().st_size,
                          size=f"{path.stat().st_size/1048576:.1f} MB", sha256=record["sha256"], url=base+path.name,
                          description=f"India {label}; four bands: mean, median, q05, q95"))
        assets.extend([path, path.with_suffix(".json")])
    boundary = root/"data/administrative/country/india-soi.geojson"
    assert soil.sha256(boundary) == verification["boundary_sha256"]
    shutil.copyfile(boundary, output/boundary.name)
    shutil.copyfile(output/"national-verification.json", directory/"national-verification.json")
    readme = """# India soil bulk density GIS

ISRIC SoilGrids 2.0 / RUN03, native 250 m. Six depths: 0-5, 5-15, 15-30,
30-60, 60-100 and 100-200 cm. One Cloud Optimized GeoTIFF per depth.

Band 1 mean, band 2 median, band 3 q05, band 4 q95. Integer units cg/cm3:
divide by 100 for g/cm3. Nodata -32768. Prediction bounds are not time changes.
CRS: Interrupted Goode Homolosine on WGS84 (+proj=igh +datum=WGS84 +units=m).

Changes: country crop and pixel-centre mask using the included DataMeet SOI
outline; source base-grid values and nodata preserved, lossless compression,
nearest-neighbour overviews. Source gaps remain. This is a static model, not
a 2026 measurement. March 2020 input snapshot; retrieved 29 November 2026.

CC BY 4.0. Attribute ISRIC - World Soil Information and DataMeet, and identify
the extraction changes. Cite Poggio et al. (2021), doi:10.5194/soil-7-217-2021.
Original source: https://files.isric.org/soilgrids/latest/data/bdod/
Country outline: https://github.com/datameet/maps

Per-depth JSON and build-manifest.json preserve exact input URLs and hashes.
national-verification.json records the complete output/source comparison.
SHA256SUMS.txt covers every asset except itself. These checks verify extraction
fidelity, not the predictive accuracy of the underlying soil model.

Reproduction and coordinate extraction:
https://github.com/yashveeeeeeer/india-geodata/tree/main/data/environment/soil-bulk-density
"""
    (output/"README.md").write_text(readme, encoding="utf-8")
    assets.extend(output/name for name in ("build-manifest.json", "national-verification.json", "india-soi.geojson", "README.md"))
    (output/"SHA256SUMS.txt").write_text("".join(f"{soil.sha256(p)}  {p.name}\n" for p in assets), encoding="utf-8")
    assets.append(output/"SHA256SUMS.txt")
    web = dict(release_tag=tag, files=files, checksums_url=base+"SHA256SUMS.txt", verification_url=base+"national-verification.json")
    (root/"docs/_data/soil_national.json").write_text(json.dumps(web, indent=2)+"\n", encoding="utf-8")
    path = directory/"metadata.json"
    metadata = json.loads(path.read_text(encoding="utf-8"))
    previous = [f for f in metadata["files"] if f.get("storage") != "release" and f["filename"] != "national-verification.json"]
    for f in previous:
        if f["filename"] == "integrity.json":
            f["description"] = "Checksums and data checks for the earlier coordinate and small raster examples"
    metadata["files"] = files + [dict(filename="national-verification.json", format="json", storage="repo", description="Full national raster verification report")] + previous
    metadata["coverage"]["inside_outline_pixels"] = manifest["outputs"][0]["inside_outline_pixels"]
    metadata["coverage"]["valid_pixels_by_depth_and_band"] = {r["depth"]: r["valid_pixels"] for r in manifest["outputs"]}
    path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    spec = importlib.util.spec_from_file_location("catalog", root/"scripts/generate-catalog.py")
    catalog = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(catalog)
    entry = catalog.process_metadata_file(str(path), str(root))
    catalog_path = root/"docs/_data/catalog.yml"
    text = catalog_path.read_text(encoding="utf-8")
    start = text.index("- name: env-soil-bulk-density\n")
    end = text.find("\n- name:", start+1)
    assert end > start
    updated = text[:start] + yaml.safe_dump([entry], allow_unicode=True, sort_keys=False).rstrip() + text[end:]
    assert [r for r in yaml.safe_load(text) if r["name"] != entry["name"]] == [r for r in yaml.safe_load(updated) if r["name"] != entry["name"]]
    catalog_path.write_text(updated, encoding="utf-8")
    (output/"release-assets.json").write_text(json.dumps([p.name for p in assets], indent=2)+"\n", encoding="utf-8")
    print("Packaged", len(files), "verified GeoTIFFs;", len(assets), "release assets")


if __name__ == "__main__":
    main()
