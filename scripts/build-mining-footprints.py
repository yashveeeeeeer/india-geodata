#!/usr/bin/env python3
"""Extract and verify the India country selection of Maus et al. mining v2.

Requires geopandas, pyogrio, shapely and pyproj. Source files are downloaded
only when absent, then checked against the reviewed upstream SHA-256 hashes.
No geometry repair, clipping, simplification, or mine-status inference occurs.
"""

import argparse
import csv
import hashlib
from io import BytesIO
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
from urllib.request import urlopen

import geopandas as gpd
import pyogrio
from pyproj import Geod
from shapely.geometry import mapping, shape


ROOT = Path(__file__).resolve().parents[1]
SOURCE_BASE = "https://download.pangaea.de/dataset/942325/files/"
SOURCE_FILES = {
    "global_mining_polygons_v2.gpkg": "6936e2743a21ba952b4de3e4b6f77099a0aa4479f7e2639d9d1b0787876a3ea1",
    "global_mining_area_per_country_v2.csv": "aab938005e61f62c9d182a8e5a69813530d405b134a808f92f5c1b626a912bbd",
}
GPKG_NAME = "india_mining_polygons_maus_v2_2019.gpkg"
GEOJSON_NAME = "india_mining_polygons_maus_v2_2019.geojson"
CHECKED_ON = "2026-11-29"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def file_record(path):
    return {"bytes": path.stat().st_size, "sha256": sha256(path)}


def integrity(path):
    with sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True) as db:
        result = db.execute("PRAGMA integrity_check").fetchall()
    require(result == [("ok",)], f"SQLite integrity check failed: {path}")
    return "ok"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=ROOT / ".cache/mining-source")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/environment/mining")
    args = parser.parse_args()
    source_dir, out = args.source_dir.resolve(), args.output_dir.resolve()
    source_dir.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    sources = {}
    for name, expected in SOURCE_FILES.items():
        path = source_dir / name
        if not path.exists():
            with urlopen(SOURCE_BASE + name, timeout=120) as response, path.open("wb") as stream:
                shutil.copyfileobj(response, stream)
        require(sha256(path) == expected, f"Upstream bytes changed; review before publishing: {name}")
        sources[name] = {"url": SOURCE_BASE + name, **file_record(path)}

    source_gpkg = source_dir / "global_mining_polygons_v2.gpkg"
    source_integrity = integrity(source_gpkg)
    world = gpd.read_file(source_gpkg, layer="mining_polygons", engine="pyogrio", fid_as_index=True)
    require(world.crs.to_epsg() == 4326, "Unexpected source CRS")
    require(world.columns.tolist() == ["ISO3_CODE", "COUNTRY_NAME", "AREA", "geometry"], "Source schema changed")
    require(len(world) == 44929 and world.index.is_unique, "Source count or IDs changed")

    with (source_dir / "global_mining_area_per_country_v2.csv").open(newline="", encoding="utf-8") as stream:
        summary = list(csv.DictReader(stream))
    require(len(summary) == world.ISO3_CODE.nunique(), "Country summary coverage differs")
    for row in summary:
        country = world.loc[world.ISO3_CODE == row["ISO3_CODE"]]
        require(len(country) == int(row["N_FEATURES"]), f"Country count differs: {row['ISO3_CODE']}")
        require(set(country.COUNTRY_NAME) == {row["COUNTRY_NAME"]}, "Country name differs")
        require(math.isclose(float(country.AREA.sum()), float(row["AREA"]), abs_tol=1e-8, rel_tol=0), "Country area sum differs")

    india = world.loc[world.ISO3_CODE == "IND"].sort_index()
    india_summary = next(row for row in summary if row["ISO3_CODE"] == "IND")
    require(len(india) == 1204 and set(india.COUNTRY_NAME) == {"India"}, "India selection differs")
    require(india.geometry.notna().all() and not india.is_empty.any() and india.is_valid.all(), "Invalid India geometry")
    require(set(india.geom_type) == {"Polygon"}, "Unexpected India geometry type")
    require(not india.geometry.has_z.any(), "Unexpected Z coordinates")
    require(india.AREA.notna().all() and (india.AREA > 0).all(), "Missing/nonpositive area")
    bounds = [float(v) for v in india.total_bounds]
    require(68 < bounds[0] < bounds[2] < 98 and 6 < bounds[1] < bounds[3] < 38, "Unexpected coordinates")

    outline_relative = "data/administrative/country/india-soi.geojson"
    # Read committed bytes so Windows checkout newline conversion cannot make
    # the recorded reference hash differ from the published reference file.
    outline_bytes = subprocess.check_output(["git", "show", "HEAD:" + outline_relative], cwd=ROOT)
    outline = gpd.read_file(BytesIO(outline_bytes)).to_crs(4326).geometry.union_all()
    require(outline.is_valid, "Invalid reference outline")
    outside = india.loc[~india.representative_point().intersects(outline)].index.tolist()
    require(not outside, "India representative points outside reference outline")
    require(india.intersects(outline).all(), "India feature outside reference outline")

    geod = Geod(ellps="WGS84")
    ellipsoidal = india.geometry.map(lambda geom: abs(geod.geometry_area_perimeter(geom)[0]) / 1e6)
    relative_difference = abs((ellipsoidal - india.AREA) / india.AREA)
    require(float(relative_difference.max()) < 0.005, "Independent area check exceeds 0.5 percent")

    # Preserve the original numeric feature IDs as the GPKG primary key and
    # as both the GeoJSON feature id and the explicit FID property.
    gpkg_path = out / GPKG_NAME
    if gpkg_path.exists():
        gpkg_path.unlink()
    os.environ["OGR_CURRENT_DATE"] = CHECKED_ON + "T00:00:00.000Z"
    frame = india.rename_axis("FID").reset_index()
    pyogrio.write_dataframe(frame, gpkg_path, layer="mining_polygons", driver="GPKG",
                            layer_options={"FID": "FID", "GEOMETRY_NAME": "geom"})
    features = []
    for fid, row in india.iterrows():
        features.append({"type": "Feature", "id": int(fid), "properties": {
            "FID": int(fid), "ISO3_CODE": row.ISO3_CODE,
            "COUNTRY_NAME": row.COUNTRY_NAME, "AREA": float(row.AREA),
        }, "geometry": mapping(row.geometry)})
    geojson_path = out / GEOJSON_NAME
    geojson_path.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                      ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8", newline="\n")

    reopened = gpd.read_file(gpkg_path, layer="mining_polygons", engine="pyogrio", fid_as_index=True).sort_index()
    require(reopened.crs.to_epsg() == 4326 and len(reopened) == len(india), "Output CRS/count differs")
    require(reopened.index.tolist() == india.index.tolist(), "GeoPackage source IDs were renumbered")
    for column in ("ISO3_CODE", "COUNTRY_NAME", "AREA"):
        require(reopened[column].tolist() == india[column].tolist(), f"Output attribute changed: {column}")
    require(reopened.geometry.to_wkb().tolist() == india.geometry.to_wkb().tolist(), "Output geometry coordinates changed")
    gpkg_integrity = integrity(gpkg_path)
    parsed = json.loads(geojson_path.read_text(encoding="utf-8"))["features"]
    require(len(parsed) == len(india), "GeoJSON count differs")
    for feature, (fid, row) in zip(parsed, india.iterrows()):
        require(feature["id"] == fid and feature["properties"] == {
            "FID": int(fid), "ISO3_CODE": row.ISO3_CODE,
            "COUNTRY_NAME": row.COUNTRY_NAME, "AREA": float(row.AREA)}, "GeoJSON attributes changed")
        require(shape(feature["geometry"]).wkb == row.geometry.wkb, "GeoJSON coordinates changed")

    source_out = out / "source"
    source_out.mkdir(exist_ok=True)
    csv_name = "global_mining_area_per_country_v2.csv"
    shutil.copyfile(source_dir / csv_name, source_out / csv_name)
    require(sha256(source_out / csv_name) == SOURCE_FILES[csv_name], "Mirrored CSV bytes changed")
    assets = {name: file_record(out / name) for name in (GPKG_NAME, GEOJSON_NAME, "source/" + csv_name)}
    report = {
        "checked_on": CHECKED_ON, "source_doi": "https://doi.org/10.1594/PANGAEA.942325",
        "imagery_year": 2019, "source_published": "2022-03-14", "selection": "ISO3_CODE = 'IND'",
        "source_assets": sources, "source_sqlite_integrity": source_integrity,
        "global_feature_count": len(world), "global_country_count": len(summary),
        "global_source_area_km2": float(world.AREA.sum()),
        "all_country_counts_and_area_sums_match_source_csv": True,
        "global_invalid_geometry_ids": [int(v) for v in world.loc[~world.is_valid].index],
        "global_invalid_geometries_note": "Unselected source features; source not repaired or republished.",
        "india_feature_count": len(india), "india_source_country_summary": india_summary,
        "india_source_area_km2": float(india.AREA.sum()),
        "india_bounds_west_south_east_north": bounds, "crs": "EPSG:4326",
        "geometry_types": {"Polygon": len(india)}, "invalid_geometry_count": 0,
        "empty_geometry_count": 0, "null_geometry_count": 0, "duplicate_fid_count": 0,
        "duplicate_geometry_count": int(india.geometry.to_wkb().duplicated().sum()),
        "source_ids_attributes_and_geometry_wkb_preserved": True,
        "geometry_processing": "Country selection only; no clipping, repair, simplification or reprojection.",
        "position_check": {"reference": outline_relative,
                           "reference_sha256": hashlib.sha256(outline_bytes).hexdigest(),
                           "reference_bytes": "Committed Git blob; no checkout newline conversion",
                           "features_not_intersecting_outline": 0,
                           "representative_points_outside_outline": 0,
                           "note": "Sanity check only; does not change the source country assignment or geometries."},
        "area_check": {"method": "pyproj.Geod WGS84 ellipsoidal polygon area",
                       "independent_total_km2": float(ellipsoidal.sum()),
                       "maximum_relative_difference": float(relative_difference.max()),
                       "note": "AREA retains the publisher's km2 values; the independent ellipsoidal calculation is not substituted."},
        "output_sqlite_integrity": gpkg_integrity, "assets": assets,
    }
    (out / "validation.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (out / "SHA256SUMS.txt").write_text("".join(f"{value['sha256']}  {name}\n" for name, value in assets.items()), encoding="utf-8", newline="\n")
    print(json.dumps({"india_features": len(india), "source_area_km2": float(india.AREA.sum()), "assets": assets}, indent=2))


if __name__ == "__main__":
    main()
