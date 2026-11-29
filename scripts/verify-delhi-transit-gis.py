#!/usr/bin/env python3
"""Independently compare every exported point/vertex and join with the source GTFS."""

import argparse
import csv
import hashlib
import io
import json
import sqlite3
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import geopandas as gpd


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def rows(archive, name):
    return csv.DictReader(io.TextIOWrapper(archive.open(name + ".txt"), encoding="utf-8-sig", newline=""))


def gtfs_seconds(value):
    h, m, s = map(int, value.split(":"))
    if h < 0 or not 0 <= m < 60 or not 0 <= s < 60:
        raise ValueError(value)
    return h * 3600 + m * 60 + s


def verify(source_dir, output_dir, report_path):
    report = {"checked_on": "2026-11-29", "scope": "Complete source-to-GIS comparison; source timetable diagnostics, not a GTFS certification or survey of positional accuracy.", "feeds": {}}
    for mode, filename in (("bus", "delhi_buses_static_gtfs_v1.zip"), ("metro", "dmrc_static_gtfs_v1.zip")):
        source = source_dir / filename
        assert digest(source) == digest(output_dir / filename), "Original ZIP changed"
        with zipfile.ZipFile(source) as archive:
            assert archive.testzip() is None
            stops_list, routes_list, trips_list = (list(rows(archive, t)) for t in ("stops", "routes", "trips"))
            stops = {r["stop_id"]: r for r in stops_list}
            routes = {r["route_id"]: r for r in routes_list}
            trips = {r["trip_id"]: r for r in trips_list}
            assert len(stops) == len(stops_list) and len(routes) == len(routes_list) and len(trips) == len(trips_list)
            assert "" not in stops and "" not in routes and "" not in trips
            agencies = {r["agency_id"] for r in rows(archive, "agency")}
            for route in routes.values():
                assert route["agency_id"] in agencies or (len(agencies) == 1 and route["agency_id"] == "")
            calendar = list(rows(archive, "calendar"))
            services = {r["service_id"] for r in calendar}
            shapes = defaultdict(list)
            for row in rows(archive, "shapes"):
                shapes[row["shape_id"]].append((int(row["shape_pt_sequence"]), float(row["shape_pt_lon"]), float(row["shape_pt_lat"])))
            for vertices in shapes.values():
                vertices.sort()
                assert len(vertices) == len({v[0] for v in vertices})
                assert all(-180 <= x <= 180 and -90 <= y <= 90 for _, x, y in vertices)
            pairs = Counter()
            for trip in trips.values():
                assert trip["route_id"] in routes and trip["shape_id"] in shapes and trip["service_id"] in services
                pairs[(trip["route_id"], trip["shape_id"])] += 1
            sequences = defaultdict(list)
            time_errors = Counter()
            after_midnight = 0
            stop_time_count = 0
            for row in rows(archive, "stop_times"):
                stop_time_count += 1
                assert row["trip_id"] in trips and row["stop_id"] in stops
                try:
                    arr, dep = gtfs_seconds(row["arrival_time"]), gtfs_seconds(row["departure_time"])
                    after_midnight += int(max(arr, dep) >= 86400)
                    time_errors["departure_before_arrival"] += int(dep < arr)
                except (ValueError, TypeError):
                    time_errors["invalid_time"] += 1
                    arr = dep = None
                sequences[row["trip_id"]].append((int(row["stop_sequence"]), arr, dep))
            for trip_id, seq in sequences.items():
                seq.sort()
                assert len(seq) == len({v[0] for v in seq})
                time_errors["backwards_between_stops"] += sum(
                    int(a[2] is not None and b[1] is not None and b[1] < a[2]) for a, b in zip(seq, seq[1:]))
            assert set(trips) == set(sequences), "Trips without stop times"
        expected_points = {key: (float(r["stop_lon"]), float(r["stop_lat"])) for key, r in stops.items()}
        expected_lines = {key: [(v[1], v[2]) for v in vertices] for key, vertices in shapes.items()}
        degenerate = {key for key, line in expected_lines.items() if len(set(line)) < 2}
        counts = {"stops": len(stops), "routes": len(routes), "trips": len(trips), "stop_times": stop_time_count,
                  "shapes": len(shapes), "shape_vertices": sum(map(len, shapes.values())), "route_shape_pairs": len(pairs)}
        prefix = "delhi-" + mode
        for layer in ("stops", "shapes", "routes"):
            payload = json.loads((output_dir / f"{prefix}-{layer}.geojson").read_text(encoding="utf-8"))
            frame = gpd.read_file(output_dir / f"{prefix}.gpkg", layer=layer)
            present = frame.loc[frame.geometry.notna()]
            assert frame.crs.to_epsg() == 4326 and present.geometry.is_valid.all() and not present.geometry.is_empty.any()
            assert len(payload["features"]) == len(frame) == (counts["route_shape_pairs"] if layer == "routes" else counts[layer])
            key = {"stops": "stop_id", "shapes": "shape_id", "routes": "route_shape_id"}[layer]
            assert frame[key].is_unique
            expected_ids = set(stops) if layer == "stops" else (set(shapes) if layer == "shapes" else {r + ":" + s for r, s in pairs})
            assert set(frame[key]) == expected_ids
            assert {f["properties"][key] for f in payload["features"]} == expected_ids
            by_id = frame.set_index(key)
            for feature in payload["features"]:
                prop = feature["properties"]
                if layer == "routes":
                    assert prop["trip_count"] == pairs[(prop["route_id"], prop["shape_id"])]
                    assert all(prop[k] == v for k, v in routes[prop["route_id"]].items())
                if layer != "stops" and prop["shape_id"] in degenerate:
                    assert feature["geometry"] is None and by_id.loc[prop[key]].geometry is None
                    assert prop["geometry_status"] == "single_point_source_shape"
                    continue
                expected = expected_points[prop["stop_id"]] if layer == "stops" else expected_lines[prop["shape_id"]]
                coords = feature["geometry"]["coordinates"]
                assert coords == (list(expected) if layer == "stops" else [list(x) for x in expected])
                gpkg_coords = list(by_id.loc[prop[key]].geometry.coords)
                assert gpkg_coords == ([expected] if layer == "stops" else expected)
                if layer == "stops":
                    assert all(prop[k] == v for k, v in stops[prop["stop_id"]].items())
        with sqlite3.connect(output_dir / f"{prefix}.gpkg") as db:
            assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        # Independent spatial sanity check: each scheduled stop against its assigned supplied shape.
        # These are diagnostics, never grounds to silently move a point or discard a route.
        stop_frame = gpd.GeoDataFrame(geometry=gpd.points_from_xy(
            [p[0] for p in expected_points.values()], [p[1] for p in expected_points.values()]), crs=4326).to_crs(32643)
        stop_geometry = dict(zip(expected_points, stop_frame.geometry))
        line_frame = gpd.read_file(output_dir / f"{prefix}.gpkg", layer="shapes").to_crs(32643).set_index("shape_id")
        stop_shape_pairs = set()
        with zipfile.ZipFile(source) as archive:
            for row in rows(archive, "stop_times"):
                stop_shape_pairs.add((row["stop_id"], trips[row["trip_id"]]["shape_id"]))
        distances = [stop_geometry[stop].distance(line_frame.loc[shape].geometry) for stop, shape in stop_shape_pairs if shape not in degenerate]
        report["feeds"][mode] = {"source_sha256": digest(source), "counts": counts,
            "calendar": calendar, "missing_foreign_keys": 0, "duplicate_primary_ids": 0,
            "routes_with_geometry": len({p[0] for p in pairs if p[1] not in degenerate}), "original_zip_unchanged": True,
            "shapes_without_line_geometry": sorted(degenerate),
            "route_shape_pairs_without_line_geometry": [list(p) for p in sorted(pairs) if p[1] in degenerate],
            "stop_shape_pairs_without_line_geometry": sum(shape in degenerate for _, shape in stop_shape_pairs),
            "all_exported_coordinates_match_source": True, "geopackage_integrity": "ok",
            "time_diagnostics": dict(time_errors), "stop_times_at_or_after_24h": after_midnight,
            "stop_shape_pairs": len(distances), "stop_shape_distance_over_100m": sum(x > 100 for x in distances),
            "stop_shape_distance_over_500m": sum(x > 500 for x in distances), "max_stop_shape_distance_m": round(max(distances), 2)}
        print(mode, report["feeds"][mode], flush=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    verify(args.source_dir, args.output_dir, args.report)
