"""Validate, package and register dated India glacier and earthquake downloads."""
import argparse
import hashlib
import json
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

ROOT = Path(__file__).resolve().parents[1]
COUNTRY = ROOT / "data/administrative/country/india-composite.geojson"
SPECS = {
    "glaciers": {
        "collection": "water-glaciers", "category": "water", "title": "Glacier Boundaries",
        "path": "data/water/glaciers", "prefix": "glims-rgi7-india-glaciers",
        "source_url": "https://www.glims.org/glacierdata/index.php",
        "credit": "RGI 7.0 Consortium / GLIMS / NSIDC",
        "license": "CC-BY-4.0", "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "terms_url": "https://rgidata.org/user_guide/01_introduction.html#data-distribution-policy",
        "citation": "RGI 7.0 Consortium (2023). Randolph Glacier Inventory, Version 7.0. NSIDC. https://doi.org/10.5067/f6jmovy5navz. India-intersecting subset via GLIMS WFS.",
        "description": "Glacier outlines from GLIMS / RGI 7.0, representing approximately year 2000, with observation dates and dated CSV and GIS downloads.",
        "note": "Circa-2000 outlines intersecting India; dates vary. Cross-border glaciers retained whole.",
    },
    "earthquakes": {
        "collection": "env-earthquakes", "category": "environment", "title": "Earthquake Events",
        "path": "data/environment/earthquakes", "prefix": "usgs-india-earthquakes",
        "source_url": "https://earthquake.usgs.gov/fdsnws/event/1/",
        "credit": "U.S. Geological Survey / contributing seismic networks",
        "license": "Public Domain", "license_url": "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits",
        "terms_url": "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits",
        "citation": "U.S. Geological Survey, ANSS Comprehensive Earthquake Catalog (ComCat). https://earthquake.usgs.gov/data/comcat/. India epicentre subset; original event IDs, network codes and source links retained.",
        "description": "Recorded earthquake epicentres within India's mapped outline, with event dates, magnitudes and depths. Dated CSV and GIS downloads from USGS ComCat.",
    },
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def unique_records(features, key):
    """A repeated identifier is safe to collapse only when all content agrees."""
    found = {}
    for feature in features:
        identifier = key(feature)
        assert identifier, "Missing source identifier"
        if identifier in found:
            assert found[identifier] == feature, f"Conflicting source identifier: {identifier}"
        found[identifier] = feature
    return list(found.values()), len(features) - len(found)


def repair_precision(geometry):
    """Accept only topological repairs with at most 1 cm boundary displacement.

    Input coordinates must be native EPSG:3857 metres. A repaired outline must
    also preserve area within 0.01 square metres. Larger changes are withheld.
    """
    if geometry is None or geometry.is_empty or geometry.area <= 0:
        return None
    fixed = shapely.make_valid(geometry)
    pending, polygons = [fixed], []
    while pending:
        part = pending.pop()
        if part.geom_type == "Polygon":
            polygons.append(part)
        elif part.geom_type in ("MultiPolygon", "GeometryCollection"):
            pending.extend(part.geoms)
    if not polygons:
        return None
    candidate = shapely.union_all(polygons)
    if not candidate.is_valid or candidate.is_empty:
        return None
    if abs(candidate.area - geometry.area) > 0.01:
        return None
    if shapely.hausdorff_distance(geometry.boundary, candidate.boundary, densify=0.25) > 0.01:
        return None
    return candidate


def select_glaciers(features, country, source_crs="EPSG:4326"):
    shapely.prepare(country)
    unique, duplicates = unique_records(features, lambda f: f["properties"]["rgi_id"])
    frame = gpd.GeoDataFrame.from_features(unique, crs=source_crs)
    report = {"input_features": len(features), "identical_id_duplicates_removed": duplicates}
    frame["geometry_repaired"] = False
    report["source_invalid_geometries"] = int((~frame.is_valid).sum())
    if frame.crs.to_epsg() == 3857:
        for index in frame.index[~frame.is_valid]:
            fixed = repair_precision(frame.at[index, "geometry"])
            if fixed is not None:
                frame.at[index, "geometry"] = fixed
                frame.at[index, "geometry_repaired"] = True
    report["precision_repairs_in_source_extract"] = int(frame.geometry_repaired.sum())
    frame = frame.to_crs("EPSG:4326")
    valid = frame.geometry.notna() & ~frame.geometry.is_empty & frame.geometry.is_valid
    valid &= frame.geometry.geom_type.isin(["Polygon", "MultiPolygon"])
    excluded = [{"id": r.rgi_id, "reason": "invalid_or_nonpolygon",
                 "bbox_intersects_india": bool(r.geometry is not None and not r.geometry.is_empty and
                                               country.intersects(shapely.box(*r.geometry.bounds)))}
                for r in frame.loc[~valid].itertuples()]
    report["invalid_geometry_excluded"] = int((~valid).sum())
    report["invalid_geometry_near_india_excluded"] = sum(r["bbox_intersects_india"] for r in excluded)
    frame = frame.loc[valid].copy()
    inside = shapely.intersects(country, frame.geometry.array)
    report["outside_india_outline_excluded"] = int((~inside).sum())
    frame = frame.loc[inside].copy()
    frame.geometry = [shapely.MultiPolygon([g]) if g.geom_type == "Polygon" else g for g in frame.geometry]
    frame["crosses_india_outline"] = ~shapely.covers(country, frame.geometry.array)
    report["cross_border_features_retained_whole"] = int(frame.crosses_india_outline.sum())
    frame["geometry_sha256"] = [hashlib.sha256(shapely.to_wkb(shapely.normalize(g))).hexdigest() for g in frame.geometry]
    assert not frame.geometry_sha256.duplicated().any(), "Distinct glacier IDs have identical outlines; review before publication"
    frame = frame.sort_values("rgi_id").reset_index(drop=True)
    report["published_features"] = len(frame)
    report["published_precision_repairs"] = int(frame.geometry_repaired.sum())
    report["published_invalid_geometries"] = int((~frame.is_valid).sum())
    report["published_duplicate_ids"] = int(frame.rgi_id.duplicated().sum())
    report["published_duplicate_geometries"] = int(frame.geometry_sha256.duplicated().sum())
    dates = pd.to_datetime(frame.src_date, utc=True, errors="coerce")
    report["source_date_min"] = dates.min().isoformat()
    report["source_date_max"] = dates.max().isoformat()
    report["missing_source_dates"] = int(dates.isna().sum())
    return frame, report, excluded


def select_earthquakes(features, country, end):
    shapely.prepare(country)
    unique, duplicates = unique_records(features, lambda f: f["id"])
    rows, excluded, outside = [], [], 0
    cutoff = datetime.fromisoformat(end.replace("Z", "+00:00")).timestamp() * 1000
    beginning = datetime(1900, 1, 1, tzinfo=timezone.utc).timestamp() * 1000
    for f in unique:
        p, geometry = f["properties"], f.get("geometry")
        assert p["type"] == "earthquake" and beginning <= p["time"] < cutoff
        if not geometry or geometry["type"] != "Point" or len(geometry["coordinates"]) < 3:
            excluded.append({"id": f["id"], "reason": "invalid_or_nonpoint"})
            continue
        lon, lat, depth = geometry["coordinates"]
        point = shapely.Point(lon, lat)
        if not point.is_valid or point.is_empty or not (-180 <= lon <= 180 and -90 <= lat <= 90):
            excluded.append({"id": f["id"], "reason": "invalid_coordinates"})
            continue
        if not country.covers(point):
            outside += 1
            continue
        # USGS Z is depth in kilometres, not GeoJSON altitude in metres.
        # Publish 2D epicentres and preserve depth explicitly as an attribute.
        rows.append({"event_id": f["id"], "time_utc": pd.to_datetime(p["time"], unit="ms", utc=True).isoformat(),
                     "updated_utc": pd.to_datetime(p["updated"], unit="ms", utc=True).isoformat(),
                     "longitude": lon, "latitude": lat, "depth_km": depth,
                     "magnitude": p.get("mag"), "magnitude_type": p.get("magType"),
                     "place": p.get("place"), "status": p.get("status"), "network": p.get("net"),
                     "source_codes": p.get("sources"), "alternate_ids": p.get("ids"),
                     "source_url": p.get("url"), "detail_url": p.get("detail"),
                     "geometry": point})
    frame = gpd.GeoDataFrame(rows, crs="EPSG:4326").sort_values(["time_utc", "event_id"]).reset_index(drop=True)
    report = {"input_features": len(features), "identical_id_duplicates_removed": duplicates,
              "invalid_geometry_excluded": len(excluded), "outside_india_outline_excluded": outside,
              "published_features": len(frame), "published_invalid_geometries": int((~frame.is_valid).sum()),
              "published_duplicate_ids": int(frame.event_id.duplicated().sum()),
              "missing_magnitudes": int(frame.magnitude.isna().sum()),
              "event_time_min_utc": frame.time_utc.min(), "event_time_max_utc": frame.time_utc.max()}
    return frame, report, excluded


def content_digest(frame):
    payload = frame.drop(columns="geometry").copy()
    payload["geometry_wkt"] = shapely.to_wkt(frame.geometry.array, rounding_precision=-1)
    return hashlib.sha256(payload.to_csv(index=False, lineterminator="\n").encode()).hexdigest()


def package(frame, kind, manifest, report, excluded, output, release_base, country_info):
    spec, date = SPECS[kind], manifest["snapshot_date"]
    stem = spec["prefix"] + "-" + date
    note = spec.get("note") or ("1900 -- " + manifest["earthquake_end_exclusive"][:10] +
                               "; epicentres inside India only. Small and historical events incomplete.")
    if kind == "glaciers" and report["invalid_geometry_near_india_excluded"]:
        note += " Invalid source outlines omitted."
    evidence = {"snapshot_date": date, "date_meaning": "Retrieval snapshot, not the observation or event date",
                "source": spec["source_url"], "credit": spec["credit"], "citation": spec["citation"],
                "license": spec["license"], "license_url": spec["license_url"], "terms_url": spec["terms_url"],
                "country_outline": country_info, "validation": report, "excluded_records": excluded,
                "sources": [s for s in manifest["sources"] if s["kind"] == kind]}
    evidence["source_archive_url"] = release_base + "/earth-science-source-responses-" + date + ".zip"
    if kind == "earthquakes":
        evidence["requested_period_utc"] = {"start_inclusive": "1900-01-01T00:00:00+00:00",
                                            "end_exclusive": manifest["earthquake_end_exclusive"],
                                            "minimum_magnitude": None}
    else:
        evidence["inventory_version"] = "RGI 7.0; target year 2000; GLIMS cutoff 2023-05-24"
        evidence["source_crs"] = manifest["glacier_source_crs"]
        evidence["geometry_processing"] = "Native EPSG:3857 coordinates reprojected locally to EPSG:4326. Invalid native shapes are repaired only when area changes by at most 0.01 square metres and boundary displacement is at most 0.01 metres; remaining invalid shapes are withheld. geometry_repaired marks accepted repairs."
        evidence["contributors_url"] = "https://rgidata.org/user_guide/appendix/contributors.html"
        evidence["regional_sources_url"] = "https://rgidata.org/user_guide/05_description_by_region.html"
    readme = (f"# {spec['title']}\n\n{note}\n\nSnapshot: {date}. CRS: EPSG:4326.\n\n"
              f"{spec['citation']} Accessed {date}.\n\nCredit: {spec['credit']}.\n"
              f"Reuse terms: {spec['license']} ({spec['license_url']}).\n\n"
              "The repository's India composite outline selects features; its source, revision and digest are in provenance.json. "
              "This selection is not a statement on disputed borders.\n\n")
    if kind == "glaciers":
        readme += ("Whole intersecting glaciers are retained, including portions across borders. Geometry is not clipped or simplified. "
                   "Native EPSG:3857 coordinates are reprojected locally to avoid rounding in the service's latitude/longitude export. "
                   "geometry_repaired flags topological repairs accepted only with at most 0.01 m boundary displacement and 0.01 square metres area change in the native coordinates. Remaining invalid shapes are withheld. "
                   "RGI 7.0 targets approximately year 2000, not the snapshot year. src_date preserves each outline's observation date. "
                   "The inventory generally maps glaciers larger than 0.01 square kilometres; it is not a current glacier-change product. "
                   "rgi_id links the CSV and GIS files; glims_id, anlys_id and subm_id preserve original references. "
                   "CSV geometry_wkt contains the full polygon. area_km2 remains the source value for the whole glacier.\n\n"
                   "Original investigators and regional references: https://rgidata.org/user_guide/appendix/contributors.html "
                   "and https://rgidata.org/user_guide/05_description_by_region.html.\n")
    else:
        readme += (f"Requested events: 1900-01-01T00:00:00Z inclusive to {manifest['earthquake_end_exclusive']} exclusive. "
                   "Only catalog earthquake events are selected, with no magnitude threshold. "
                   "Offshore epicentres and earthquakes outside the country outline are omitted even if felt in India. "
                   "Small earthquakes and early historical periods are incompletely recorded. "
                   "Catalog locations and magnitudes may be revised after this snapshot. "
                   "event_id links the CSV and GIS files. GIS points are 2D; depth_km is positive downwards, "
                   "as supplied by USGS, and is not an altitude coordinate. Repeated coordinates with different event IDs remain distinct events.\n")
    extras = {"README.md": readme, "provenance.json": json.dumps(evidence, ensure_ascii=False, indent=2) + "\n"}
    csv = output / (stem + ".csv.gz")
    flat = frame.drop(columns="geometry").copy()
    if kind == "glaciers":
        flat["geometry_wkt"] = shapely.to_wkt(frame.geometry.array, rounding_precision=-1)
    flat.to_csv(csv, index=False, lineterminator="\n", compression={"method": "gzip", "mtime": 0})
    key = "rgi_id" if kind == "glaciers" else "event_id"
    back_csv = pd.read_csv(csv, keep_default_na=False)
    assert back_csv[key].tolist() == frame[key].tolist()
    if kind == "glaciers":
        assert shapely.equals_exact(shapely.from_wkt(back_csv.geometry_wkt), frame.geometry.array, 1e-10, normalize=True).all()
    else:
        assert abs(back_csv.longitude.to_numpy() - frame.longitude.to_numpy()).max() < 1e-10
        assert abs(back_csv.latitude.to_numpy() - frame.latitude.to_numpy()).max() < 1e-10
    assets = [("CSV (WKT) · gzip" if kind == "glaciers" else "CSV · gzip", csv)]
    for fmt, suffix, driver in [("GeoPackage · ZIP", ".gpkg", "GPKG"), ("GeoJSON · ZIP", ".geojson", "GeoJSON")]:
        raw = output / (stem + suffix)
        frame.to_file(raw, driver=driver, index=False)
        restored = gpd.read_file(raw)
        assert restored.crs.to_epsg() == 4326 and restored[key].tolist() == frame[key].tolist()
        assert restored.is_valid.all()
        assert shapely.equals_exact(restored.geometry.array, frame.geometry.array, 1e-8, normalize=True).all()
        if kind == "glaciers":
            for flag in ("crosses_india_outline", "geometry_repaired"):
                assert restored[flag].tolist() == frame[flag].tolist()
            assert (pd.to_datetime(restored.src_date, utc=True).array.as_unit("ns") ==
                    pd.to_datetime(frame.src_date, utc=True).array.as_unit("ns")).all()
        else:
            for field in ("depth_km", "magnitude"):
                pd.testing.assert_series_equal(restored[field], frame[field], check_dtype=False, check_names=False)
            assert (pd.to_datetime(restored.time_utc, utc=True, format="ISO8601").array.as_unit("ns") ==
                    pd.to_datetime(frame.time_utc, utc=True, format="ISO8601").array.as_unit("ns")).all()
        archive = output / (raw.name + ".zip")
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zipped:
            zipped.write(raw, raw.name)
            for name, text in extras.items():
                zipped.writestr(name, text)
        assets.append((fmt, archive))
    write_json(output / (stem + "-provenance.json"), evidence)
    return {"id": stem, "collection": spec["collection"], "title": spec["title"],
            "version": ("RGI 7.0 · " if kind == "glaciers" else "") + date,
            "snapshot_date": date, "coverage_note": note, "source_url": spec["source_url"],
            "credit": spec["credit"], "license": spec["license"], "license_url": spec["license_url"],
            "feature_count": len(frame), "content_sha256": content_digest(frame),
            "validation": report, "downloads": [{"format": fmt, "filename": path.name,
                "url": release_base + "/" + path.name, "bytes": path.stat().st_size, "sha256": sha(path)} for fmt, path in assets]}


def retain_editions(old, additions):
    result = list(old)
    for entry in additions:
        prior = next((e for e in result if e["id"] == entry["id"]), None)
        if prior:
            assert prior == entry, "An existing dated edition is immutable; use a new date for changed content"
            continue
        if any(e["collection"] == entry["collection"] and e["content_sha256"] == entry["content_sha256"] for e in result):
            continue
        result.append(entry)
    return result


def source_archive(manifest, sources, output):
    files = {s["file"]: s for s in manifest["sources"]}
    files.update({s["count_response"]["file"]: s["count_response"] for s in manifest["sources"] if "count_response" in s})
    path = output / ("earth-science-source-responses-" + manifest["snapshot_date"] + ".zip")
    if path.exists():
        with zipfile.ZipFile(path) as archive:
            assert json.loads(archive.read("sources.json")) == manifest
            for name, info in files.items():
                assert hashlib.sha256(archive.read(name)).hexdigest() == info["sha256"]
        return
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        archive.write(sources / "sources.json", "sources.json")
        for name, info in sorted(files.items()):
            assert sha(sources / name) == info["sha256"]
            archive.write(sources / name, name)
        archive.writestr("README.txt", "Original anonymous GLIMS RGI 7.0 WFS and USGS FDSN source responses. "
            "Query URLs, UTC retrieval timestamps and SHA-256 digests are in sources.json. "
            "Broad queries include areas outside India; use the filtered downloads for portal coverage.\n"
            "RGI 7.0 Consortium / GLIMS / NSIDC: CC BY 4.0, https://doi.org/10.5067/f6jmovy5navz\n"
            "USGS / contributing seismic networks: https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits\n")


def register(index, output, release_tag, origin):
    write_json(ROOT / "docs/earth-science/editions.json", index)
    write_json(ROOT / "docs/_data/earth_science_editions.json", index)
    for spec in SPECS.values():
        entries = [e for e in index["editions"] if e["collection"] == spec["collection"]]
        latest = max(entries, key=lambda e: e["snapshot_date"])
        folder = ROOT / spec["path"]
        files = []
        for edition in sorted(entries, key=lambda e: e["snapshot_date"], reverse=True):
            for f in edition["downloads"]:
                files.append({"filename": f["filename"], "format": f["format"], "size_bytes": f["bytes"],
                    "size": f"{f['bytes'] / 1048576:.1f} MB", "sha256": f["sha256"], "edition": edition["version"],
                    "storage": "release", "release_tag": f["url"].split("/releases/download/")[1].rsplit("/", 1)[0],
                    "row_count": edition["feature_count"], "coordinate_system": "EPSG:4326", "derived": True})
        metadata = {"name": spec["collection"], "title": spec["title"], "description": spec["description"],
            "category": spec["category"], "level": "national", "dataset_kind": "versioned-geodata",
            "guide_url": "/earth-science/#" + spec["collection"], "guide_label": "Choose version & download",
            "coverage": {"spatial": latest["coverage_note"], "temporal": "See snapshot and per-record dates", "admin_level": None},
            "sources": [{"name": spec["credit"], "url": spec["source_url"], "authority": spec["credit"]}],
            "license": {"id": spec["license"], "name": spec["license"], "url": spec["license_url"]},
            "citation": spec["citation"], "formats": [f["format"] for f in latest["downloads"]],
            "coordinate_system": "EPSG:4326", "storage": {"repo_files": False, "release_tag": files[0]["release_tag"]},
            "last_updated": latest["snapshot_date"], "checked_on": latest["snapshot_date"], "files": files}
        metadata["attributes"] = ({
            "rgi_id": "Unique RGI 7.0 glacier identifier; CSV/GIS join key",
            "glims_id": "Original GLIMS glacier identifier",
            "anlys_id": "Original GLIMS analysis identifier",
            "subm_id": "Original GLIMS submission identifier",
            "src_date": "Source outline observation date, not the download date",
            "area_km2": "Source area of the whole glacier, including any cross-border portion",
            "crosses_india_outline": "True when the whole retained glacier extends outside the selection outline",
            "geometry_repaired": "Topological repair verified within 0.01 m boundary displacement and 0.01 square metres area change in native coordinates",
            "geometry_wkt": "CSV polygon geometry in EPSG:4326"
        } if spec["collection"] == "water-glaciers" else {
            "event_id": "USGS preferred event identifier; CSV/GIS join key",
            "time_utc": "Earthquake origin time in UTC",
            "updated_utc": "Source record's last update in UTC",
            "longitude": "Epicentre longitude in degrees, EPSG:4326",
            "latitude": "Epicentre latitude in degrees, EPSG:4326",
            "depth_km": "USGS depth in kilometres, positive downwards; not GeoJSON altitude",
            "magnitude": "Preferred magnitude; blank when absent, never replaced with zero",
            "magnitude_type": "Magnitude scale supplied by USGS",
            "status": "USGS review status at retrieval",
            "network": "Contributing seismic network code",
            "alternate_ids": "Source event aliases retained verbatim",
            "source_url": "Original event page"
        })
        write_json(folder / "metadata.json", metadata)
        provenance_path = output / (latest["id"] + "-provenance.json")
        # An unchanged collection may have retained its older published edition.
        if not provenance_path.exists():
            assert (folder / "provenance.json").exists()
            continue
        provenance = read_json(provenance_path)
        write_json(folder / "provenance.json", provenance)
        with zipfile.ZipFile(output / (latest["id"] + ".geojson.zip")) as archive:
            readme = archive.read("README.md").decode("utf-8")
        owner, repository = origin.removeprefix("https://github.com/").split("/")
        (folder / "README.md").write_text(readme + f"\nDownloads: https://{owner}.github.io/{repository}/earth-science/#" + spec["collection"] + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--release-tag", required=True)
    parser.add_argument("--register", action="store_true")
    args = parser.parse_args()
    manifest = read_json(args.sources / "sources.json")
    origin = subprocess.check_output(["git", "remote", "get-url", "origin"], cwd=ROOT, text=True).strip().removesuffix(".git")
    assert origin.startswith("https://github.com/")
    reference = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    country_path = COUNTRY.relative_to(ROOT).as_posix()
    country_bytes = subprocess.check_output(["git", "show", reference + ":" + country_path], cwd=ROOT)
    country = gpd.GeoDataFrame.from_features(json.loads(country_bytes)["features"], crs="EPSG:4326").geometry.union_all()
    assert country.is_valid
    country_info = {"path": country_path, "sha256": hashlib.sha256(country_bytes).hexdigest(),
        "revision": reference, "source": "DataMeet / repository composite India outline",
        "license": "CC-BY-4.0", "source_url": origin + "/blob/" + reference + "/data/administrative/country/README.md"}
    args.output.mkdir(parents=True, exist_ok=True)
    previous = ROOT / "docs/earth-science/editions.json"
    old = read_json(previous)["editions"] if previous.exists() else []
    additions = []
    for kind in SPECS:
        features = []
        for entry in manifest["sources"]:
            if entry["kind"] != kind:
                continue
            path = args.sources / entry["file"]
            assert sha(path) == entry["sha256"] and path.stat().st_size == entry["bytes"]
            batch = read_json(path)["features"]
            assert len(batch) == entry["count"]
            features.extend(batch)
        if kind == "glaciers":
            frame, report, excluded = select_glaciers(features, country, manifest["glacier_source_crs"])
        else:
            frame, report, excluded = select_earthquakes(features, country, manifest["earthquake_end_exclusive"])
        assert len(frame) and report["published_invalid_geometries"] == report["published_duplicate_ids"] == 0
        assert report["input_features"] == sum(report[k] for k in ("identical_id_duplicates_removed", "invalid_geometry_excluded", "outside_india_outline_excluded", "published_features"))
        print(kind, json.dumps(report), flush=True)
        identifier = SPECS[kind]["prefix"] + "-" + manifest["snapshot_date"]
        prior = next((e for e in old if e["id"] == identifier), None)
        if prior:
            assert prior["content_sha256"] == content_digest(frame) and prior["validation"] == report, "Existing dated data changed"
            for f in prior["downloads"]:
                local = args.output / f["filename"]
                if local.exists():
                    assert sha(local) == f["sha256"], "Existing archive bytes changed"
            additions.append(prior)
        elif not any(e["collection"] == SPECS[kind]["collection"] and e["content_sha256"] == content_digest(frame) for e in old):
            additions.append(package(frame, kind, manifest, report, excluded, args.output,
                                     origin + "/releases/download/" + args.release_tag, country_info))
    index = {"editions": retain_editions(old, additions)}
    write_json(args.output / "editions.json", index)
    source_archive(manifest, args.sources, args.output)
    if args.register:
        register(index, args.output, args.release_tag, origin)


if __name__ == "__main__":
    main()
