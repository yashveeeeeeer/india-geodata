"""Package validated UGI captures for the mining page without contact attributes.

Requires geopandas, pyogrio and shapely. Input files remain read-only.
No credentials, account responses or decoding material are part of this script.
"""
import argparse
import hashlib
import json
import re
import sqlite3
import zipfile
from collections import defaultdict
from pathlib import Path

import geopandas as gpd
from shapely.geometry import shape

LAYERS = {
    "major_lease_concessions": {
        "label": "Major lease concessions", "count": 2575, "invalid": 28,
        "sha256": "ae2cdb71c1094a0c9f192d1fee7802937ce291cba248c33106844a20c6a1f57d",
        "fields": ["gid", "mine_code", "state", "district", "taluka", "village_na", "mineral_na", "mineral_ca", "lease_area", "mode_of_gr"],
    },
    "minor_lease_concessions": {
        "label": "Minor lease concessions", "count": 36864, "invalid": 15,
        "sha256": "be9eaae4da3965cbc5bfc869173f3bd28988e42cef456fcb7788989c8103f1c7",
        "fields": ["gid", "objectid_1", "mine_code", "state", "district", "taluka", "village", "vil_name11"],
    },
    "auctioned_reserved_mineral_blocks": {
        "label": "Auctioned / reserved mineral blocks", "count": 236, "invalid": 3,
        "sha256": "1854a9386f4624bd77e652f466d6327ba11f3d015b183ae19954a4d2d3143f0c",
        "fields": ["gid", "mine_code", "block_name", "state", "district", "taluka_teh", "village", "mineral_na", "mineral_ca", "block_area", "mode_of_gr"],
    },
}
DATE = "2026-11-29"
BASE = "https://github.com/yashveeeeeeer/india-geodata"
TERMS = "Source redistribution terms unverified; no open license is claimed. UGI data is not covered by the website CC BY 4.0 license or the separate Maus CC BY-SA 4.0 license."


def digest(path):
    data = path.read_bytes()
    return {"filename": path.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def collection(features):
    return {"type": "FeatureCollection", "features": features}


def slug(label):
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-") or "unassigned"


def normalized(value):
    return " ".join(str(value).upper().split()) if value is not None else "UNASSIGNED"


def package(source, output):
    output.mkdir(parents=True, exist_ok=True)
    gpkg = output / f"india_ugi_mining_layers_{DATE}.gpkg"
    # Only replace this script's own derivative, never a source file.
    if gpkg.exists():
        gpkg.unlink()
    report = {"retrieved_on": DATE, "source": "https://ugi.pmgatishakti.gov.in/",
              "terms": TERMS, "geometry_changes": "None; original coordinates, ring order, source-invalid and duplicate geometries retained.",
              "coverage": "Complete against the three observed portal inventories, not every real-world Indian lease.",
              "layers": []}
    files = []
    for key, spec in LAYERS.items():
        source_path = source / (key + ".geojson")
        assert digest(source_path)["sha256"] == spec["sha256"], f"Unexpected input: {key}"
        original = json.loads(source_path.read_bytes())["features"]
        assert len(original) == spec["count"]
        assert sorted(f["properties"]["gid"] for f in original) == list(range(1, spec["count"] + 1))
        features, invalid, groups = [], [], defaultdict(list)
        for f in original:
            geom = shape(f["geometry"])
            assert geom.geom_type == "MultiPolygon" and not geom.is_empty
            p = {k: f["properties"][k] for k in spec["fields"]}
            p["source_geometry_valid"] = geom.is_valid
            clean = {"type": "Feature", "id": f["properties"]["gid"], "properties": p, "geometry": f["geometry"]}
            features.append(clean)
            if not geom.is_valid:
                invalid.append(p["gid"])
            groups[(normalized(p["state"]), normalized(p["district"]))].append(clean)
        assert len(invalid) == spec["invalid"]
        geojson = output / (key + ".geojson")
        geojson.write_text(json.dumps(collection(features), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
        restored = json.loads(geojson.read_bytes())["features"]
        assert restored == features
        assert all(a["geometry"] == b["geometry"] and a["id"] == b["id"] for a, b in zip(original, restored))
        frame = gpd.GeoDataFrame.from_features(features, crs="EPSG:4326")
        frame.to_file(gpkg, layer=key, driver="GPKG", engine="pyogrio", index=False)
        back = gpd.read_file(gpkg, layer=key, engine="pyogrio")
        assert list(back.gid) == list(frame.gid)
        assert all(a.wkb == b.wkb for a, b in zip(frame.geometry, back.geometry))
        native = None
        if key == "auctioned_reserved_mineral_blocks":
            native = output / (key + "_native_crs.gpkg")
            if native.exists():
                native.unlink()
            frame.set_crs(None, allow_override=True).to_file(native, layer=key, driver="GPKG", engine="pyogrio", index=False)
            with sqlite3.connect(native) as conn:
                assert conn.execute("SELECT srs_id FROM gpkg_geometry_columns").fetchone()[0] != 4326
                assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            native_back = gpd.read_file(native, layer=key, engine="pyogrio")
            assert all(a.wkb == b.wkb for a, b in zip(frame.geometry, native_back.geometry))
        district_zip = output / (key + "_by_district.zip")
        manifest, seen = [], set()
        with zipfile.ZipFile(district_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for index, ((state, district), rows) in enumerate(sorted(groups.items()), 1):
                name = f"{slug(state)}/{slug(district)}-{index:03d}.geojson"
                info = zipfile.ZipInfo(name, date_time=(2026, 11, 29, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, json.dumps(collection(rows), ensure_ascii=False, separators=(",", ":")))
                manifest.append({"file": name, "state_group": state, "district_group": district, "records": len(rows)})
            archive.writestr("manifest.json", json.dumps(manifest, indent=2))
            archive.writestr("TERMS.txt", TERMS + "\nSource: https://ugi.pmgatishakti.gov.in/\nRetrieved: " + DATE + "\nSee the accompanying repository README for CRS, field exclusions and quality notes.\n")
        with zipfile.ZipFile(district_zip) as archive:
            assert archive.testzip() is None
            for row in manifest:
                for feature in json.loads(archive.read(row["file"]))["features"]:
                    assert feature == features[feature["id"] - 1]
                    assert feature["id"] not in seen
                    seen.add(feature["id"])
        assert len(seen) == spec["count"]
        all_fields = set().union(*(f["properties"].keys() for f in original))
        report["layers"].append({"key": key, "label": spec["label"], "records": len(features),
            "input": digest(source_path), "retained_source_fields": spec["fields"],
            "omitted_source_fields": sorted(all_fields - set(spec["fields"])),
            "added_fields": {"source_geometry_valid": "Shapely validity check; false means the source geometry was retained with a known issue."},
            "source_invalid_gids": invalid, "district_groups": len(groups),
            "geojson_geometry_and_selected_properties_exact": True, "gpkg_geometry_exact": True,
            "district_files_exact_and_complete": True,
            "output_crs": "EPSG:4326", "source_crs_verified": native is None,
            "crs_note": "Source EWKB embeds EPSG:4326." if native is None else "Source WKB has no SRID and catalogue CRS is blank. EPSG:4326 is a working assignment only; coordinates not transformed. Native GeoPackage retains undefined CRS."})
        files.extend([geojson, district_zip])
        if native:
            files.append(native)
    with sqlite3.connect(gpkg) as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        conn.execute("CREATE TABLE ugi_layer_provenance (layer_name TEXT PRIMARY KEY, metadata_json TEXT NOT NULL)")
        for r in report["layers"]:
            conn.execute("INSERT INTO ugi_layer_provenance VALUES (?,?)", (r["key"], json.dumps({**r, "terms": TERMS})))
    files.append(gpkg)
    report["total_records"] = sum(r["records"] for r in report["layers"])
    report["sqlite_integrity"] = "ok"
    report["files"] = [digest(p) for p in sorted(files)]
    dump(output / "publication-validation.json", report)
    metadata = {
        "name": "env-ugi-mining-leases-blocks", "title": "PM GatiShakti mining leases and blocks",
        "description": "39,675 source polygons: 2,575 major leases, 36,864 minor leases and 236 auctioned/reserved blocks. Source IDs and coordinates retained; contact fields omitted. Source reuse terms unverified.",
        "category": "environment", "level": "mining",
        "coverage": {"spatial": report["coverage"], "temporal": "Retrieved 29 November 2026; source update and validity dates unknown"},
        "sources": [{"name": "PM GatiShakti Public / UGI, Ministry of Mines layers", "url": report["source"], "authority": "Ministry of Mines / PM GatiShakti Public / UGI"}],
        "license": {"id": "Terms unverified", "name": "Source reuse terms unverified; no open license claimed", "url": BASE + "/blob/main/data/environment/mining/ugi/README.md#terms"},
        "terms_summary": TERMS, "formats": ["gpkg", "geojson", "zip"],
        "coordinate_system": "EPSG:4326 for major/minor. Auction EPSG:4326 is a working assignment only; separate undefined-CRS copy included.",
        "storage": {"repo_files": True, "release_tag": None}, "guide_url": "/mining/", "guide_label": "Mining map and downloads",
        "dataset_kind": "source-concessions-and-auction-blocks", "checked_on": DATE,
        "metadata_url": BASE + "/blob/main/data/environment/mining/ugi/metadata.json",
        "limitations": ["Not current operating mine footprints or evidence of present legal validity.", "46 invalid source geometries retained. Positional review flags unresolved.", "Auction source datum unknown. Area units not universally verified.", TERMS],
        "files": [{**digest(p), "size_bytes": p.stat().st_size, "size": f"{p.stat().st_size / 1048576:.1f} MB", "format": p.suffix[1:], "storage": "repo"} for p in sorted(files)]}
    dump(output / "metadata.json", metadata)
    hashes = [digest(p) for p in sorted(output.iterdir()) if p.is_file() and p.name != "SHA256SUMS.txt"]
    (output / "SHA256SUMS.txt").write_text("".join(f"{d['sha256']}  {d['filename']}\n" for d in hashes), encoding="utf-8", newline="\n")
    print(json.dumps({"records": report["total_records"], "files": report["files"], "checks": "passed"}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("data/environment/mining/ugi"))
    args = parser.parse_args()
    assert args.input_dir.resolve() != args.output_dir.resolve()
    package(args.input_dir, args.output_dir)
