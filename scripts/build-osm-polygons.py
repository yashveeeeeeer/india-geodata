"""Build dated OSM gap additions without adding duplicate catalog collections."""
import argparse
import gzip
import hashlib
import json
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://download.geofabrik.de/asia/india/"
LICENSE = "https://opendatacommons.org/licenses/odbl/1-0/"
HEALTH = {"hospital", "clinic"}
PARKS = {"park", "playground", "recreation_ground"}
LANDUSE = {"residential", "industrial", "commercial", "retail", "farmland", "farmyard",
           "orchard", "allotments", "quarry", "landfill", "meadow", "grass", "scrub", "heath"}
THEMES = {
    "healthcare": {"collection": "healthcare-facilities", "title": "Hospital and clinic boundaries",
        "note": "OSM-mapped sites only; coverage varies by location."},
    "landuse": {"collection": "env-landuse", "title": "Additional land-use polygons",
        "note": "Selected OSM land uses; excludes existing Hyderabad coverage and Goa. Partial coverage."},
    "parks": {"collection": "env-landuse", "title": "Additional parks and playgrounds",
        "note": "OSM-mapped areas; excludes existing Hyderabad coverage and Goa. Partial coverage."},
}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def geometry_keys(geometries):
    return [hashlib.sha256(shapely.to_wkb(shapely.normalize(g))).hexdigest() for g in geometries]


def clean(frame, country, existing=None):
    """Reject unresolved shapes; deduplicate geometry and conflicting source IDs."""
    frame = frame.copy()
    report = {"input_features": len(frame)}
    valid = frame.geometry.notna() & ~frame.geometry.is_empty & frame.geometry.is_valid
    valid &= frame.geometry.geom_type.isin(["Polygon", "MultiPolygon"])
    report["invalid_or_nonpolygon_excluded"] = int((~valid).sum())
    frame = frame.loc[valid].copy()
    # A single-part MultiPolygon and the same Polygon are one boundary.
    # A consistent type also prevents GeoPackage writers from changing IDs' shapes.
    frame.geometry = [shapely.MultiPolygon([g]) if g.geom_type == "Polygon" else g for g in frame.geometry]
    shapely.prepare(country)
    inside = shapely.covers(country, frame.geometry.array)
    report["outside_country_outline_excluded"] = int((~inside).sum())
    frame = frame.loc[inside].copy()
    if existing is not None:
        if isinstance(existing, shapely.STRtree):
            overlaps = np.zeros(len(frame), dtype=bool)
            overlaps[np.unique(existing.query(frame.geometry.array, predicate="intersects")[0])] = True
        else:
            shapely.prepare(existing)
            overlaps = shapely.intersects(existing, frame.geometry.array)
        report["existing_coverage_excluded"] = int(overlaps.sum())
        frame = frame.loc[~overlaps].copy()
    else:
        report["existing_coverage_excluded"] = 0
    frame["geometry_sha256"] = geometry_keys(frame.geometry)
    # Geofabrik IDs are retained verbatim. Do not infer an OSM way/relation type.
    # Conflicting shapes for the same exported ID and layer are withheld.
    group_keys = ["source_layer", "osm_id"]
    conflicts = frame.groupby(group_keys)["geometry_sha256"].nunique()
    conflicts = set(conflicts[conflicts > 1].index)
    conflict_rows = pd.Series([tuple(row) in conflicts for row in frame[group_keys].itertuples(index=False, name=None)], index=frame.index)
    report["conflicting_source_id_rows_excluded"] = int(conflict_rows.sum())
    frame = frame.loc[~conflict_rows].copy()
    report["duplicate_geometry_rows_removed"] = int(frame.geometry_sha256.duplicated().sum())
    frame = frame.sort_values(["geometry_sha256", "source_layer", "source_zone", "osm_id"])
    frame = frame.drop_duplicates("geometry_sha256").reset_index(drop=True)
    frame["boundary_id"] = "osm-" + frame.geometry_sha256
    report["published_features"] = len(frame)
    report["published_invalid_geometries"] = int((~frame.geometry.is_valid).sum())
    report["published_duplicate_geometries"] = int(frame.geometry_sha256.duplicated().sum())
    assert sum(report[k] for k in ("invalid_or_nonpolygon_excluded", "outside_country_outline_excluded",
        "existing_coverage_excluded", "conflicting_source_id_rows_excluded", "duplicate_geometry_rows_removed",
        "published_features")) == report["input_features"]
    assert frame.boundary_id.is_unique and not report["published_invalid_geometries"]
    return frame, report


def content_digest(frame):
    columns = ["boundary_id", "osm_id", "fclass", "name"]
    text = frame.sort_values("boundary_id")[columns].fillna("").to_json(orient="records", force_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_zip(target, files, text_files):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in files:
            info = zipfile.ZipInfo(path.name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            with path.open("rb") as source, archive.open(info, "w", force_zip64=True) as dest:
                while chunk := source.read(1024 * 1024):
                    dest.write(chunk)
        for name, content in text_files.items():
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, content.encode("utf-8"))
    with zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None


def package(frame, theme, date, report, sources, output, release_base):
    spec = THEMES[theme]
    stem = f"osm-{theme}-{date}"
    columns = ["boundary_id", "osm_id", "name", "fclass", "source_layer", "source_zone", "geometry_sha256", "geometry"]
    frame = frame[columns].copy()
    frame["snapshot_date"] = date
    work = output / "working" / stem
    work.mkdir(parents=True, exist_ok=True)
    gpkg, geojson = work / f"{stem}.gpkg", work / f"{stem}.geojson"
    if gpkg.exists():
        gpkg.unlink()
    frame.to_file(gpkg, layer=theme, driver="GPKG", engine="pyogrio")
    frame.to_file(geojson, driver="GeoJSON", engine="pyogrio", RFC7946="YES", COORDINATE_PRECISION=15)
    # Independent readback catches format conversion, missing geometry and ID loss.
    for path in (gpkg, geojson):
        back = gpd.read_file(path)
        assert len(back) == len(frame) and back.boundary_id.tolist() == frame.boundary_id.tolist()
        assert back.geometry.is_valid.all() and not back.geometry.is_empty.any()
        assert back.crs.to_epsg() == 4326
        assert shapely.equals_exact(back.geometry.array, frame.geometry.array, tolerance=1e-12, normalize=True).all()
    attributes = pd.DataFrame(frame.drop(columns="geometry"))
    attributes["geometry_wkt"] = shapely.to_wkt(frame.geometry.array, rounding_precision=-1)
    csv = output / f"{stem}.csv.gz"
    with csv.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as compressed:
        compressed.write(attributes.to_csv(index=False, lineterminator="\n").encode("utf-8"))
    back = pd.read_csv(csv, dtype=str, keep_default_na=False)
    assert back.boundary_id.tolist() == frame.boundary_id.tolist()
    assert shapely.equals_exact(shapely.from_wkt(back.geometry_wkt), frame.geometry.array, tolerance=1e-12, normalize=True).all()
    provenance = {"snapshot_date": date, "date_meaning": "Geofabrik dated extract, not a legal boundary effective date",
        "source": SOURCE, "credit": "OpenStreetMap contributors; extracts by Geofabrik", "license": LICENSE,
        "coverage": spec["note"], "sources": sources, "validation": report}
    readme = (f"# {spec['title']}\n\nSnapshot: {date}. EPSG:4326.\n\n{spec['note']}\n\n"
        "OpenStreetMap contributors; extracts by Geofabrik.\n"
        f"Data license: Open Database License 1.0 ({LICENSE}). Retain attribution and the ODbL license; "
        "adapted databases remain under ODbL.\n\n"
        "These are community-mapped features, not certified legal boundaries. "
        "Dates identify source extracts, not when boundaries took effect. "
        "boundary_id links the CSV and GIS files. CSV geometry_wkt contains EPSG:4326 polygons. "
        "Invalid shapes, conflicting exported IDs, repeated geometry and features outside the repository's India outline are excluded. "
        "Land use and parks also exclude features intersecting the existing Hyderabad land-use coverage and the Goa state outline. "
        "Original source IDs are retained; their OSM element type is not inferred. "
        "No point-to-polygon matches are asserted for the existing NIC healthcare data.\n")
    extras = {"README.md": readme, "provenance.json": json.dumps(provenance, indent=2) + "\n"}
    assets = [("CSV (WKT) · gzip", csv)]
    for fmt, path in [("GeoPackage · ZIP", gpkg), ("GeoJSON · ZIP", geojson)]:
        target = output / (path.name + ".zip")
        write_zip(target, [path], extras)
        assets.append((fmt, target))
    return {"id": stem, "collection": spec["collection"], "theme": theme, "title": spec["title"],
        "version": date, "snapshot_date": date, "coverage_note": spec["note"], "source_url": SOURCE,
        "credit": "OpenStreetMap contributors; extracts by Geofabrik", "license": "ODbL-1.0", "license_url": LICENSE,
        "content_sha256": content_digest(frame), "feature_count": len(frame), "validation": report,
        "downloads": [{"format": fmt, "filename": p.name, "url": release_base + "/" + p.name,
            "bytes": p.stat().st_size, "sha256": sha(p)} for fmt, p in assets]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--release-base", required=True)
    parser.add_argument("--existing-index", type=Path)
    args = parser.parse_args()
    records = read_json(args.sources / "sources-verified.json")
    args.output.mkdir(parents=True, exist_ok=True)
    paths = {"country": ROOT / "data/administrative/country/india-composite.geojson",
        "hyderabad": ROOT / "data/environment/landuse/hyderabad/Hyderabad_Landuse.geojson",
        "states": ROOT / "data/administrative/states/datameet/Admin2.shp"}
    print("Reading existing coverage masks", flush=True)
    country = gpd.read_file(paths["country"]).geometry.union_all()
    hyderabad = gpd.read_file(paths["hyderabad"])
    states = gpd.read_file(paths["states"])
    goa = states.loc[states.ST_NM.eq("Goa")].geometry.union_all()
    assert not goa.is_empty
    existing = shapely.STRtree(list(shapely.make_valid(hyderabad.geometry.array)) + [shapely.make_valid(goa)])
    prior = read_json(args.existing_index) if args.existing_index and args.existing_index.exists() else {"editions": []}
    editions = list(prior["editions"])
    for date in sorted({r["snapshot_date"] for r in records}):
        print(f"Reading source snapshot {date}", flush=True)
        inputs = [r for r in records if r["snapshot_date"] == date]
        assert len(inputs) == 6 and len({r["zone"] for r in inputs}) == 6
        frames = {theme: [] for theme in THEMES}
        for source in inputs:
            for layer in ("pois", "landuse"):
                directory = args.sources / date / source["zone"]
                for member in source["members"]:
                    assert sha(directory / member["name"]) == member["sha256"], "Changed source bytes"
                path = directory / f"gis_osm_{layer}_a_free_1.shp"
                frame = gpd.read_file(path).to_crs(4326)
                frame["osm_id"] = frame.osm_id.astype(str)
                frame["source_layer"] = layer
                frame["source_zone"] = source["zone"]
                if layer == "pois":
                    frames["healthcare"].append(frame.loc[frame.fclass.isin(HEALTH)])
                else:
                    frames["landuse"].append(frame.loc[frame.fclass.isin(LANDUSE)])
                frames["parks"].append(frame.loc[frame.fclass.isin(PARKS)])
        published_keys = set()
        for theme in ("healthcare", "parks", "landuse"):
            parts = frames[theme]
            print(f"Checking {theme} {date}", flush=True)
            frame = gpd.GeoDataFrame(pd.concat(parts, ignore_index=True), crs=4326)
            frame, report = clean(frame, country, None if theme == "healthcare" else existing)
            repeated = frame.boundary_id.isin(published_keys)
            report["other_theme_geometry_excluded"] = int(repeated.sum())
            frame = frame.loc[~repeated].copy()
            report["published_features"] = len(frame)
            published_keys.update(frame.boundary_id)
            assert len(frame), "Cannot publish an empty edition"
            digest = content_digest(frame)
            same_id = next((e for e in editions if e["id"] == f"osm-{theme}-{date}"), None)
            if same_id:
                assert same_id["content_sha256"] == digest, "Dated edition changed; publish an explicit revision instead"
                continue
            if any(e.get("theme") == theme and e.get("content_sha256") == digest for e in editions):
                print(f"Unchanged {theme} {date}; no duplicate edition", flush=True)
                continue
            entry = package(frame, theme, date, report, inputs, args.output, args.release_base)
            editions.append(entry)
            print(json.dumps({"theme": theme, "date": date, **report}), flush=True)
    index = {"editions": editions, "scope_inputs": {k: {"path": str(p.relative_to(ROOT)).replace('\\', '/'), "sha256": sha(p)} for k, p in paths.items()},
        "scope_policy": "Whole features only. Land use and parks exclude Hyderabad mapped coverage and all Goa conservatively. Healthcare adds polygon geometry; NIC points are separate and not joined."}
    (args.output / "editions.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    (args.output / "sources.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
