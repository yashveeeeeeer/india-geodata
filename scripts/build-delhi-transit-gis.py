#!/usr/bin/env python3
"""Convert supplied Delhi GTFS coordinates to GIS without moving or simplifying them."""

import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString


SOURCES = {
    "bus": "delhi_buses_static_gtfs_v1.zip",
    "metro": "dmrc_static_gtfs_v1.zip",
}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_table(archive, name):
    return pd.read_csv(archive.open(name + ".txt"), dtype=str, keep_default_na=False)


def shape_lines(points):
    """Keep every source vertex, ordered by the numeric GTFS sequence."""
    points = points.copy()
    points["sequence"] = pd.to_numeric(points.shape_pt_sequence, errors="raise")
    if points.duplicated(["shape_id", "sequence"]).any():
        raise ValueError("Duplicate shape sequences")
    records = []
    for shape_id, group in points.groupby("shape_id", sort=True):
        group = group.sort_values("sequence", kind="stable")
        xy = list(zip(group.shape_pt_lon.astype(float), group.shape_pt_lat.astype(float)))
        usable = len(set(xy)) >= 2
        records.append({"shape_id": shape_id, "vertex_count": len(xy),
                        "geometry_method": "supplied_gtfs_shape",
                        "geometry_status": "supplied" if usable else "single_point_source_shape",
                        "geometry": LineString(xy) if usable else None})
    return gpd.GeoDataFrame(records, crs="EPSG:4326")


def build(source_dir, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    summary = {"retrieved_on": "2026-11-29", "crs": "EPSG:4326", "feeds": {}}
    for mode, filename in SOURCES.items():
        source = source_dir / filename
        with zipfile.ZipFile(source) as archive:
            if archive.testzip() is not None:
                raise ValueError(f"Corrupt ZIP: {filename}")
            stops, routes, trips, points, agency, calendar = (
                read_table(archive, name) for name in
                ("stops", "routes", "trips", "shapes", "agency", "calendar"))
        for frame, key in ((stops, "stop_id"), (routes, "route_id"), (trips, "trip_id")):
            if frame[key].eq("").any() or frame[key].duplicated().any():
                raise ValueError(f"Invalid or duplicate {key}")
        shapes = shape_lines(points)
        stop_gis = gpd.GeoDataFrame(stops, geometry=gpd.points_from_xy(
            stops.stop_lon.astype(float), stops.stop_lat.astype(float)), crs=4326)
        stop_gis["geometry_method"] = "supplied_gtfs_stop"
        links = trips.groupby(["route_id", "shape_id"], dropna=False).size().rename("trip_count").reset_index()
        if set(links.shape_id) - set(shapes.shape_id) or set(links.route_id) - set(routes.route_id):
            raise ValueError("Unresolved route or shape reference")
        # Each pair is retained. Several supplied shapes can belong to one route.
        route_gis = links.merge(routes, on="route_id", validate="many_to_one").merge(
            shapes, on="shape_id", validate="many_to_one")
        route_gis = gpd.GeoDataFrame(route_gis, crs=4326)
        route_gis["route_shape_id"] = route_gis.route_id + ":" + route_gis.shape_id
        for frame in (stop_gis, shapes, route_gis):
            frame["network"] = mode
            frame["source_credit"] = "Delhi Transport Stack; " + "; ".join(agency.agency_name)
            present = frame.loc[frame.geometry.notna()]
            if present.geometry.is_empty.any() or not present.geometry.is_valid.all():
                raise ValueError("Empty or invalid source geometry")
        prefix = "delhi-" + mode
        package = output_dir / (prefix + ".gpkg")
        if package.exists():
            package.unlink()
        for layer, frame in (("stops", stop_gis), ("shapes", shapes), ("routes", route_gis)):
            frame.to_file(package, layer=layer, driver="GPKG", engine="pyogrio")
            # Python JSON preserves the full floating-point coordinate precision.
            (output_dir / f"{prefix}-{layer}.geojson").write_text(
                frame.to_json(drop_id=True, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        routes.to_csv(output_dir / f"{prefix}-routes.csv", index=False)
        links.to_csv(output_dir / f"{prefix}-route-shape-links.csv", index=False)
        shutil.copyfile(source, output_dir / filename)
        summary["feeds"][mode] = {
            "original_filename": filename, "source_sha256": sha256(source),
            "stops": len(stops), "routes": len(routes), "trips": len(trips),
            "shapes": len(shapes), "shape_vertices": len(points), "route_shape_pairs": len(links),
            "routes_with_geometry": route_gis.loc[route_gis.geometry.notna()].route_id.nunique(),
            "shapes_without_line_geometry": shapes.loc[shapes.geometry.isna()].shape_id.tolist(),
            "calendar_start": calendar.start_date.min(), "calendar_end": calendar.end_date.max(),
            "agencies": agency.to_dict("records"), "bounds": stop_gis.total_bounds.tolist(),
        }
        print(mode, summary["feeds"][mode], flush=True)
    (output_dir / "build-summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    build(args.source_dir, args.output_dir)
