"""Register checked editions inside the two existing catalog entries."""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--source-manifest", type=Path, required=True)
    parser.add_argument("--nic-file", type=Path, required=True)
    parser.add_argument("--published-on", required=True)
    args = parser.parse_args()
    origin = subprocess.check_output(["git", "remote", "get-url", "origin"], cwd=ROOT, text=True).strip().removesuffix(".git")
    assert origin.startswith("https://github.com/")
    repo = origin.removeprefix("https://github.com/")
    reference = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    index = json.loads((args.build / "editions.json").read_text(encoding="utf-8"))
    for extension in ("dbf", "prj", "shx"):
        relative = f"data/administrative/states/datameet/Admin2.{extension}"
        index["scope_inputs"]["states_" + extension] = {"path": relative, "sha256": digest(ROOT / relative)}
    for edition in index["editions"]:
        if edition.get("content_sha256"):
            edition.setdefault("scope_inputs", dict(index["scope_inputs"]))
    nic = json.loads(args.nic_file.read_text(encoding="utf-8-sig"))
    assert all(f["geometry"]["type"] == "Point" for f in nic["features"])
    hyderabad = json.loads((ROOT / "data/environment/landuse/hyderabad/Hyderabad_Landuse.geojson").read_text(encoding="utf-8-sig"))
    legacy = []
    files = []
    for name, fmt in [("Hyderabad_Landuse.geojson", "GeoJSON"), ("Hyderabad_Landuse.zip", "Shapefile · ZIP")]:
        path = ROOT / "data/environment/landuse/hyderabad" / name
        relative = path.relative_to(ROOT).as_posix()
        published_bytes = subprocess.check_output(["git", "show", reference + ":" + relative], cwd=ROOT)
        files.append({"format": fmt, "filename": name,
            "url": f"https://raw.githubusercontent.com/{repo}/{reference}/data/environment/landuse/hyderabad/{name}",
            "bytes": len(published_bytes), "sha256": hashlib.sha256(published_bytes).hexdigest()})
    legacy.append({"id": "hyderabad-existing", "collection": "env-landuse", "theme": "hyderabad",
        "title": "Hyderabad land use (original)", "version": "Existing edition; date undocumented", "snapshot_date": None,
        "coverage_note": "Hyderabad only; includes parks and playgrounds.", "source_url": origin + "/blob/" + reference + "/data/environment/landuse/hyderabad/Readme.md",
        "credit": "Hyderabad Municipal Spatial Data; original ArcGIS Online source map", "license": "CC-BY-SA-2.5-IN",
        "license_url": "https://creativecommons.org/licenses/by-sa/2.5/in/", "feature_count": len(hyderabad["features"]), "downloads": files})
    legacy.append({"id": "nic-healthcare-existing", "collection": "healthcare-facilities", "theme": "nic-points",
        "title": "Healthcare facility points (NIC)", "version": "Existing edition; date undocumented", "snapshot_date": None,
        "coverage_note": "NIC facility point locations.", "source_url": "https://healthgis.in/",
        "credit": "NIC HealthGIS / National Health Mission", "license": "India-OGL",
        "license_url": "https://data.gov.in/government-open-data-license-india", "feature_count": len(nic["features"]),
        "downloads": [{"format": "GeoJSON", "filename": "INDIA_HEALTH_FACILITIES_NIC.geojson",
            "url": origin + "/releases/download/healthcare/facilities/INDIA_HEALTH_FACILITIES_NIC.geojson",
            "bytes": args.nic_file.stat().st_size, "sha256": digest(args.nic_file)}]})
    for entry in legacy:
        old = next((e for e in index["editions"] if e["id"] == entry["id"]), None)
        if old:
            assert [f["sha256"] for f in old["downloads"]] == [f["sha256"] for f in entry["downloads"]], "Legacy files changed; register an explicit dated revision"
        else:
            index["editions"].append(entry)
    urls = [f["url"] for e in index["editions"] for f in e["downloads"]]
    assert len(urls) == len(set(urls)), "Repeated downloads in edition index"
    assert len(index["editions"]) == len({e["id"] for e in index["editions"]})
    index["published_on"] = args.published_on
    write(ROOT / "docs/polygons/editions.json", index)
    write(ROOT / "docs/_data/polygon_editions.json", index)
    shutil.copyfile(args.source_manifest, ROOT / "data/environment/landuse/osm-snapshots.json")
    shutil.copyfile(args.build / "sources.json", ROOT / "data/environment/landuse/osm-source-checks.json")
    for key, path in [("env-landuse", "data/environment/landuse"), ("healthcare-facilities", "data/healthcare/facilities")]:
        metadata_path = ROOT / path / "metadata.json"
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        metadata["description"] = ("Land-use and park polygons, with dated OSM additions and the original Hyderabad files."
            if key == "env-landuse" else "Healthcare facility points and dated hospital and clinic boundaries.")
        metadata["guide_url"] = "/polygons/#" + key
        metadata["dataset_kind"] = "versioned-polygons"
        metadata["guide_label"] = "Choose version & download"
        metadata["metadata_url"] = "/india-geodata/polygons/editions.json"
        metadata["coverage"] = {"spatial": "India; partial mapped coverage varies by source and edition",
            "temporal": "See dated editions; legacy source dates are undocumented", "admin_level": None}
        metadata["license"] = {"id": "Per source", "name": "Source-specific licences",
            "url": f"https://{repo.split('/')[0]}.github.io/{repo.split('/')[1]}/polygons/#{key}"}
        osm_source = {"name": "OpenStreetMap contributors / Geofabrik", "url": "https://download.geofabrik.de/asia/india/",
            "authority": "OpenStreetMap contributors; regional extracts by Geofabrik"}
        metadata["sources"] = [s for s in metadata["sources"] if "Geofabrik" not in s["name"]] + [osm_source]
        rows = []
        for edition in index["editions"]:
            if edition["collection"] != key:
                continue
            for file in edition["downloads"]:
                row = {"filename": file["filename"], "format": file["format"],
                    "size": f"{file['bytes'] / 1048576:.1f} MB", "size_bytes": file["bytes"],
                    "sha256": file["sha256"], "edition": edition["version"],
                    "description": edition["title"], "source_url": edition["source_url"],
                    "license": edition["license"], "coordinate_system": "EPSG:4326"}
                if "/releases/download/" in file["url"]:
                    row["storage"] = "release"
                    row["release_tag"] = file["url"].split("/releases/download/")[1].rsplit("/", 1)[0]
                else:
                    row["storage"] = "repo"
                    row["filename"] = "hyderabad/" + file["filename"]
                rows.append(row)
        metadata["files"] = rows
        metadata["formats"] = list(dict.fromkeys(f["format"] for f in rows))
        metadata["storage"]["repo_files"] = key == "env-landuse"
        metadata["last_updated"] = args.published_on
        write(metadata_path, metadata)


if __name__ == "__main__":
    main()
