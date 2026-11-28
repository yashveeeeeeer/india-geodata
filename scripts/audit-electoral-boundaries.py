#!/usr/bin/env python3
"""Audit electoral editions and package unchanged source geometries.

pip install geopandas pyarrow
python scripts/audit-electoral-boundaries.py --local-gis /path/to/INDIA_GIS

Downloads are cached in .cache/electoral/sources. Release assets go to
.cache/electoral/release. No geometry repair, dissolve or CRS assignment is
performed. The historical PC archive deliberately retains its unknown CRS.
"""

import argparse
import csv
import hashlib
import json
import shutil
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen

import geopandas as gpd
import pandas as pd
import pyarrow.parquet as pq
import shapely

ROOT = Path(__file__).resolve().parents[1]
TAG = "electoral-boundaries-2026-11"
RELEASE = f"https://github.com/yashveeeeeeer/india-geodata/releases/download/{TAG}"
OLD_RELEASE = "https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral/constituencies"
SUPPLEMENT_COMMIT = "ea7b72fc761815bfd2392b19793d5af2deb52455"
ECI_MIRROR_COMMIT = "730263a08afa3cf7a0cd12db68bcddc90aefcc03"
SUPPLEMENT = "https://github.com/shijithpk/2024_maps_supplement"
HISTORICAL = "https://uva.theopenscholar.com/sandip-sukhtankar/data"
HISTORICAL_ZIP = "https://uva.theopenscholar.com/files/sandip-sukhtankar/files/ac_all_final_april_2012.zip"
CHECKED = "2026-11-28"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(url, path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(Request(url, headers={"User-Agent": "India-Geodata-boundary-audit/1.0"}), timeout=90) as response:
            data = response.read()
        path.write_bytes(data)
    return path


def inspect(frame, keys, state_key, excluded=None):
    excluded = excluded if excluded is not None else pd.Series(False, index=frame.index)
    seats = frame.loc[~excluded]
    valid = frame.geometry.is_valid
    bounds = frame.total_bounds.tolist()
    duplicate = seats.duplicated(keys, keep=False)
    invalid_rows = frame.loc[~valid, keys].astype(str).to_dict("records")
    return {
        "features": len(frame), "constituency_features": len(seats),
        "display_only_features": int(excluded.sum()),
        "unique_keys": len(seats[keys].drop_duplicates()),
        "duplicate_extra_rows": int(seats.duplicated(keys).sum()),
        "duplicate_keys": seats.loc[duplicate, keys].drop_duplicates().astype(str).to_dict("records"),
        "null_keys": int(seats[keys].isna().any(axis=1).sum()),
        "invalid_geometries": int((~valid).sum()), "invalid_keys": invalid_rows,
        "empty_geometries": int(frame.geometry.is_empty.sum()),
        "null_geometries": int(frame.geometry.isna().sum()),
        "geometry_types": {str(k): int(v) for k, v in frame.geom_type.value_counts().items()},
        "crs": str(frame.crs) if frame.crs else "Unknown (no .prj)",
        "bounds": bounds,
        "bounds_within_india_extent": bool(65 <= bounds[0] < bounds[2] <= 100 and 5 <= bounds[1] < bounds[3] <= 40),
        "key_columns": keys, "state_column": state_key,
        "state_counts": {str(k): int(v) for k, v in seats.groupby(state_key).size().items()} if state_key else {},
    }


def zip_files(files, target, note):
    # Fixed timestamps make archives reproducible across machines and checkouts.
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(files):
            info = zipfile.ZipInfo(path.name, (2026, 11, 28, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
        info = zipfile.ZipInfo("EDITION.txt", (2026, 11, 28, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(info, note.encode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-gis", type=Path, help="Reuse the existing INDIA_GIS release files")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/electoral")
    args = parser.parse_args()
    cache = args.cache.resolve()
    sources = cache / "sources"
    output = cache / "release"
    sources.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    editions, audit, components = [], {}, []

    def register(id, level, region, label, vintage, source, license, caution, details="", license_url=None):
        entry = dict(id=id, level=level, region=region, label=label, vintage=vintage,
                     source_url=source, license=license, caution=caution, details=details, downloads=[])
        if license_url:
            entry["license_url"] = license_url
        editions.append(entry)
        return entry

    def download(entry, path, format, url=None):
        entry["downloads"].append(dict(format=format, url=url or f"{RELEASE}/{path.name}",
                                       bytes=path.stat().st_size, sha256=digest(path)))

    def record(entry, frame, keys, state, paths, excluded=None):
        report = inspect(frame, keys, state, excluded)
        report["inputs"] = [{"filename": p.name, "sha256": digest(p), "bytes": p.stat().st_size} for p in paths]
        entry["validation"] = {k: report[k] for k in ("features", "unique_keys", "display_only_features", "invalid_geometries", "duplicate_extra_rows", "crs")}
        audit[entry["id"]] = report
        return report

    # Existing release files: use local copies, then verify their hashes against
    # the public release separately before publication.
    for level, noun in [("AC", "Assembly"), ("PC", "Parliament")]:
        for provider in ("Susewind", "LGD"):
            stem = f"{provider}_{noun}_Constituencies" + ("_2014" if provider == "Susewind" else "")
            local = args.local_gis / "indian_admin_boundaries/releases/constituencies" if args.local_gis else sources
            path = local / (stem + ".parquet")
            if not path.exists():
                path = fetch(f"{OLD_RELEASE}/{stem}.parquet", sources / (stem + ".parquet"))
            frame = gpd.read_parquet(path)
            susewind = provider == "Susewind"
            entry = register(f"{provider.lower()}-{level.lower()}", level, "India",
                "2014 reference -- Susewind" if susewind else "Mixed vintage -- LGD-labelled",
                "2014 election reference; not a 2014 delimitation" if susewind else "Mixed pre/post-2008; collection date is not a boundary year",
                "https://doi.org/10.4119/unibi/2674065" if susewind else "https://github.com/ramSeraph/indian_admin_boundaries/releases/tag/constituencies",
                "CC BY-NC-SA 4.0" if susewind else "CC0 as distributed upstream; source terms also apply",
                ("Incomplete coverage; some invalid polygons." if susewind else "Mixed boundary eras; not a current national map."),
                ("2014 is the election reference. State names and codes belong to this edition. The AC conversion notes list 16 lost seats; additional coverage gaps exist. PC conversion has 540 features, not 543."
                 if susewind else "Modern LGD codes do not establish the geometry date. Older Assam and Jammu & Kashmir boundaries remain. AC rows include repeated seat identifiers across districts; do not treat each row as a seat."),
                "https://creativecommons.org/licenses/by-nc-sa/4.0/" if susewind else "https://github.com/ramSeraph/indian_admin_boundaries/blob/main/LICENSE")
            keys = ["state", level.lower()] if susewind else ["st_code", level.lower() + "_no"]
            record(entry, frame, keys, keys[0], [path])
            if provider == "LGD" and level == "PC":
                entry["caution"] = "Mixed vintages; state/PC-number pairs collide. Use pc_id."
                entry["details"] += " Daman & Diu and Dadra & Nagar Haveli both have st_code=39, pc_no=1; pc_id remains unique (543 values)."
                audit[entry["id"]]["unique_pc_id"] = int(frame.pc_id.nunique())
            for ext, fmt in [("parquet", "GeoParquet"), ("geojsonl.7z", "GeoJSONL · 7z"), ("pmtiles", "PMTiles")]:
                asset = local / f"{stem}.{ext}"
                if not asset.exists():
                    asset = fetch(f"{OLD_RELEASE}/{stem}.{ext}", sources / f"{stem}.{ext}")
                download(entry, asset, fmt, f"{OLD_RELEASE}/{asset.name}")

    for level, folder, stem, license in [
        ("AC", "assembly", "India_AC", "CC BY 2.5 India"),
        ("PC", "parliamentary", "india_pc_2019", "CC BY-SA 2.5 India")]:
        directory = ROOT / f"data/electoral/{folder}-constituencies/national"
        paths = [p for p in directory.glob(stem + ".*") if p.suffix in {".shp", ".shx", ".dbf", ".prj", ".cpg", ".sbn", ".sbx"}]
        entry = register(f"datameet-{level.lower()}", level, "India",
            "Mixed vintage -- DataMeet" if level == "AC" else "2019 reference -- DataMeet",
            "Mixed pre/post-2008" if level == "AC" else "2019 election reference; before Assam 2023 and J&K 2022",
            f"https://github.com/datameet/maps/tree/master/{folder}-constituencies", license,
            "Mixed vintages and repeated seat IDs." if level == "AC" else "2019 boundaries; not the 2024 election map.",
            "Original shapefile components are packaged unchanged. Feature counts are not a completeness certificate.",
            "https://creativecommons.org/licenses/" + ("by/2.5/in/" if level == "AC" else "by-sa/2.5/in/"))
        frame = gpd.read_file(directory / (stem + ".shp"))
        record(entry, frame, ["ST_CODE", "AC_NO" if level == "AC" else "PC_CODE"], "ST_CODE", paths)
        bundle = output / ("datameet_ac_mixed.zip" if level == "AC" else "datameet_pc_2019.zip")
        zip_files(paths, bundle, f"{entry['label']}\n{entry['vintage']}\nSource: {entry['source_url']}\nLicense: {license} ({entry['license_url']})\n{entry['caution']}\nGeometry unchanged. See https://yashveeeeeeer.github.io/india-geodata/electoral/\n")
        download(entry, bundle, "Shapefile ZIP")

    simple = ROOT / "data/electoral/parliamentary-constituencies/national/india_pc_2019_simplified.geojson"
    entry = register("datameet-pc-simplified", "PC", "India", "2019 reference -- simplified", "2019 election reference",
        "https://github.com/datameet/maps/tree/master/parliamentary-constituencies", "CC0 (Arun Ganesh)",
        "Web display; simplified geometry with invalid polygons.", license_url="https://creativecommons.org/publicdomain/zero/1.0/")
    record(entry, gpd.read_file(simple), ["st_code", "pc_no"], "st_code", [simple])
    download(entry, simple, "GeoJSON", "https://raw.githubusercontent.com/yashveeeeeeer/india-geodata/main/" + simple.relative_to(ROOT).as_posix())

    # Historical archives are preserved without assigning a guessed CRS.
    for level, folder in [("AC", "assembly"), ("PC", "parliamentary")]:
        directory = ROOT / f"data/electoral/{folder}-constituencies/eci-statewise"
        paths = sorted(p for p in directory.glob("*.*") if p.suffix in {".shp", ".shx", ".dbf", ".prj"})
        frames = []
        for path in sorted(directory.glob("*.shp")):
            frame = gpd.read_file(path)
            component = inspect(frame, ["ST_CODE", level + "_NO"], "ST_CODE")
            component["filename"] = path.name
            component["sha256"] = digest(path)
            components.append(component)
            frames.append(frame)
        frame = gpd.GeoDataFrame(pd.concat(frames, ignore_index=True))
        entry = register(f"eci-archive-{level.lower()}", level, "India", "Historical ECI archive -- CRS unresolved",
            "Pre-2008 labels in sampled records; exact nationwide vintage unresolved",
            f"https://github.com/yashveeeeeeer/india-geodata/tree/main/data/electoral/{folder}-constituencies/eci-statewise",
            "Original ECI/DataMeet source terms; archive license undocumented",
            "No CRS. AC coordinates are misplaced; unsuitable for spatial joins." if level == "AC" else "No CRS declaration. Confirm coordinates and vintage before spatial joins.",
            "Andhra Pradesh AC 242 Adilabad and PC 2 Parvathipuram identify older geography. This is evidence for those records, not proof that every state has the same year. No coordinates or attributes were changed.")
        record(entry, frame, ["ST_CODE", level + "_NO"], "ST_CODE", paths)
        bundle = output / f"eci_historical_{level.lower()}_crs_unresolved.zip"
        zip_files(paths, bundle, f"{entry['label']}\n{entry['vintage']}\nSource: {entry['source_url']}\n{entry['caution']}\nLicense: {entry['license']}\nNo CRS has been assigned.\n")
        download(entry, bundle, "Shapefile ZIP · original coordinates")

    # Link the author's research-use download directly; do not relicense it.
    path = fetch(HISTORICAL_ZIP, sources / "ac_all_final_april_2012.zip")
    pre = sources / "pre2008"
    pre.mkdir(exist_ok=True)
    with zipfile.ZipFile(path) as archive:
        for name in ["AC_All_Final" + ext for ext in (".shp", ".shx", ".dbf", ".prj")]:
            (pre / name).write_bytes(archive.read(name))
    entry = register("pre2008-ac", "AC", "India", "Pre-2008 -- corrected ECI (2012 file)",
        "Before the 2009 election; author update April 2012",
        HISTORICAL, "Research use with credit to Sandip Sukhtankar and Manasa Patnam",
        "Research use with credit; approximate, not village-scale.",
        "4,109 features and unique ST_CODE + AC_NO keys. J&K has only 76 records. The State column disagrees with the modal state label within ST_CODE for 59 rows; use ST_CODE and independently reconcile district/PC assignments. The author's 2012 update is a file date, not a delimitation year.", HISTORICAL)
    record(entry, gpd.read_file(pre / "AC_All_Final.shp"), ["ST_CODE", "AC_NO"], "ST_CODE", sorted(pre.glob("*")))
    download(entry, path, "Shapefile ZIP · author's download", HISTORICAL_ZIP)

    supplements = [
        ("jk-ac-2022", "AC", "Jammu & Kashmir", "2022 delimitation -- 2024 map", "J&K 2022 order; 2024 source update", "j_and_k_assembly_new_borders", ["state_id", "seat_id"], "state_id", "seat_id", "9999"),
        ("assam-pc-2023", "PC", "Assam", "2023 delimitation -- 2024 map", "Assam 2023 order", "assam_ls_new_borders", ["state_ut_code", "ls_seat_code"], "state_ut_code", "ls_seat_code", "999"),
        ("jk-pc-2022", "PC", "Jammu & Kashmir", "2022 delimitation -- 2024 map", "J&K 2022 order", "j_and_k_ls_new_borders", ["state_ut_code", "ls_seat_code"], "state_ut_code", "ls_seat_code", "999"),
        ("ladakh-pc-2024", "PC", "Ladakh", "2024 reference -- Ladakh", "2024 election reference; UT formed 2019", "ladakh_ls_new_borders", ["state_ut_code", "ls_seat_code"], "state_ut_code", "ls_seat_code", "999"),
        ("india-pc-2024", "PC", "India", "2024 reference -- community map", "2019 base with Assam 2023 and J&K 2022 replacements", "india_ls_seats_545", ["state_ut_code", "ls_seat_code"], "state_ut_code", "ls_seat_code", "999"),
        ("sikkim-ac-2024", "AC", "Sikkim", "2008 framework -- 2024 map", "2008 framework; 2024 election reference", "sikkim_assembly_updated", ["ac_num"], None, "ac_num", "9999"),
    ]
    for id, level, region, label, vintage, stem, keys, state, id_col, sentinel in supplements:
        url = f"https://raw.githubusercontent.com/shijithpk/2024_maps_supplement/{SUPPLEMENT_COMMIT}/{stem}.geojson"
        path = fetch(url, sources / (stem + ".geojson"))
        frame = gpd.read_file(path)
        mixed = id == "india-pc-2024"
        entry = register(id, level, region, label, vintage, f"{SUPPLEMENT}/tree/{SUPPLEMENT_COMMIT}",
            "DataMeet CC BY-SA 2.5 India base + Unlicense supplements" if mixed else "Unlicense (Shijith P. K.)",
            "Approximate display map; extra areas are not seats." if id != "sikkim-ac-2024" else "31 territorial seats. Sangha (32) has no territorial polygon.",
            "Community geometry, not a certified boundary survey. The author warns about image-georeferencing errors. Original geometry and all source attributes are retained; translated labels are unverified. Use is_constituency to exclude display-only areas. Geometric validity does not establish positional accuracy.",
            f"{SUPPLEMENT}/blob/{SUPPLEMENT_COMMIT}/LICENSE")
        if id == 'sikkim-ac-2024':
            entry['caution'] = '31 territorial seats; Sangha (32) is non-territorial.'
            entry['nonterritorial_constituencies'] = [dict(number=32, name='Sangha',
                geometry=None, geometry_status='not_applicable_nonterritorial',
                source_url='https://ceo.sikkim.gov.in/Home/ElectionLinkDesc?EID=10013')]
        excluded = frame[id_col].astype(str).eq(sentinel)
        expected = {"jk-ac-2022": (90, 1), "assam-pc-2023": (14, 0),
                    "jk-pc-2022": (5, 1), "ladakh-pc-2024": (1, 1),
                    "india-pc-2024": (543, 2), "sikkim-ac-2024": (31, 0)}
        if (int((~excluded).sum()), int(excluded.sum())) != expected[id]:
            raise ValueError(f"Unexpected seat/display feature counts: {id}")
        if region != "India" and set(frame.loc[~excluded, id_col].astype(int)) != set(range(1, expected[id][0] + 1)):
            raise ValueError(f"Missing or unexpected seat numbers: {id}")
        record(entry, frame, keys, state, [path], excluded)
        entry["source_download_url"] = url
        # Add flags to derivatives; preserve source coordinates, attributes and CRS.
        frame["is_constituency"] = ~excluded
        frame["geometry_valid"] = frame.geometry.is_valid
        geojson = output / f"{id}.geojson"
        parquet = output / f"{id}.parquet"
        source_json = json.loads(path.read_text(encoding="utf-8"))
        provenance = {"source_url": url, "source_sha256": digest(path),
                      "vintage": vintage, "license": entry["license"],
                      "license_url": entry["license_url"],
                      "attribution": "Shijith P. K.; DataMeet Trust base" if mixed else "Shijith P. K.",
                      "changes": "Added is_constituency and geometry_valid; geometry unchanged",
                      "notes": entry["caution"]}
        source_json["india_geodata"] = provenance
        for feature, is_seat, valid in zip(source_json["features"], ~excluded, frame.geometry.is_valid):
            feature["properties"]["is_constituency"] = bool(is_seat)
            feature["properties"]["geometry_valid"] = bool(valid)
        geojson.write_text(json.dumps(source_json, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        frame.to_parquet(parquet, index=False)
        table = pq.read_table(parquet)
        metadata = dict(table.schema.metadata or {})
        metadata[b"india_geodata"] = json.dumps(provenance, ensure_ascii=False).encode("utf-8")
        pq.write_table(table.replace_schema_metadata(metadata), parquet)
        # Verify conversion independently of the writer's row count.
        for result in [gpd.read_file(geojson), gpd.read_parquet(parquet)]:
            if len(result) != len(frame) or not shapely.equals_exact(result.geometry.array, frame.geometry.array, 0).all():
                raise ValueError(f"Geometry changed during conversion: {id}")
            if result["is_constituency"].tolist() != (~excluded).tolist():
                raise ValueError(f"Lost display-area flags: {id}")
        download(entry, geojson, "GeoJSON")
        download(entry, parquet, "GeoParquet")

    # ECI results mirror: inspect bytes, but link upstream until redistribution
    # terms and the now-unavailable primary endpoint can be established.
    for region, slug, code in [("Assam", "assam", "S03"), ("Kerala", "kerala", "S11"),
                               ("Puducherry", "puducherry", "U07"), ("Tamil Nadu", "tamil_nadu", "S22"),
                               ("West Bengal", "west_bengal", "S25")]:
        url = f"https://raw.githubusercontent.com/saisantoshv3/assemnbly_gis_files/{ECI_MIRROR_COMMIT}/2026_assembly_election/{slug}_{code}/{slug}.geojson"
        path = fetch(url, sources / f"eci-2026-{slug}.geojson")
        frame = gpd.read_file(path)
        entry = register(f"eci-2026-{slug}", "AC", region, "2026 results reference -- external mirror",
            "Assam 2023 framework; 2026 results reference" if slug == "assam" else "2026 results reference; exact polygon vintage not independently established",
            f"https://github.com/saisantoshv3/assemnbly_gis_files/tree/{ECI_MIRROR_COMMIT}",
            "No license declared in mirror; original ECI terms unresolved",
            "External source; check geometry and reuse terms before analysis.",
            "The publisher identifies ECI's May 2026 results portal as the source. The primary Assam endpoint returned 404 during this audit. File year is not proof of delimitation year. We checked keys, geometry and counts, not every boundary segment. West Bengal's 2016 enclave adjustments require separate confirmation.")
        record(entry, frame, ["ST_CODE", "AC_NO"], "ST_CODE", [path])
        download(entry, path, "GeoJSON · external mirror", url)

    published = ROOT / "docs/electoral"
    published.mkdir(parents=True, exist_ok=True)
    audit_payload = {"checked_on": CHECKED, "software": {"geopandas": gpd.__version__, "shapely": shapely.__version__},
                     "method": "Full-file read; key uniqueness, nulls, geometry validity, CRS, bounds, per-state counts, SHA-256. No topology repair. No nationwide positional certification.",
                     "editions": audit, "eci_state_files": components}
    (published / "validation.json").write_text(json.dumps(audit_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    payload = {"checked_on": CHECKED, "release_tag": TAG, "editions": editions}
    (published / "editions.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (ROOT / "docs/_data/electoral_editions.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (published / "validation.csv").open("w", newline="", encoding="utf-8") as stream:
        fields = ["id", "level", "region", "version", "features", "unique_keys", "display_only_features", "invalid_geometries", "duplicate_extra_rows", "crs"]
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        for entry in editions:
            writer.writerow({"id": entry["id"], "level": entry["level"], "region": entry["region"], "version": entry["label"], **entry["validation"]})
    # Each asset has a separate, machine-readable provenance/terms record.
    (output / "editions.json").write_bytes((published / "editions.json").read_bytes())
    (output / "validation.json").write_bytes((published / "validation.json").read_bytes())
    (output / "validation.csv").write_bytes((published / "validation.csv").read_bytes())
    (output / "SHA256SUMS.txt").write_text("".join(f"{digest(p)}  {p.name}\n" for p in sorted(output.iterdir()) if p.is_file() and p.name != "SHA256SUMS.txt"), encoding="utf-8")
    print(f"Audited {len(editions)} editions and {len(components)} historical state files. Assets: {output}")


if __name__ == "__main__":
    main()
