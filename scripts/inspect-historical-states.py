#!/usr/bin/env python3
"""Inspect existing historical district snapshots and optionally dissolve locally.

Requires geopandas, pyarrow, shapely, pyproj. Source files are never modified.
Derived files are research candidates, not approved historical boundaries.
"""
import argparse
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely import make_valid, union_all
from shapely.geometry import GeometryCollection, Point, mapping

YEARS = [1941, 1951, 1961, 1971, 1981, 1991, 2001]
PROBES = [
    {"place": "Dehradun", "longitude": 78 + 2 / 60 + 34 / 3600,
     "latitude": 30 + 19 / 60 + 12 / 3600,
     "source_url": "https://nndehradun.uk.gov.in/nagar-nigam-dehradun/"},
    {"place": "New Delhi IMD station", "longitude": 77.2, "latitude": 28 + 35 / 60,
     "source_url": "https://metnet.imd.gov.in/imddir/obs_result_details.php?field1=42182"},
]


def polygons(geometry):
    if geometry.geom_type == "Polygon":
        return [geometry]
    if hasattr(geometry, "geoms"):
        return [p for g in geometry.geoms for p in polygons(g)]
    return []


def polygonal(geometry):
    parts = polygons(make_valid(geometry))
    return union_all(parts) if parts else GeometryCollection()


def area_km2(geometry):
    return float(gpd.GeoSeries([geometry], crs="OGC:CRS84").to_crs(6933).area.iloc[0] / 1e6)


def inspect(source_dir, derived_dir=None):
    report = {"schema_version": 1, "area_crs": "EPSG:6933", "area_units": "km2",
              "status": "source inspection; no exact-date geometry approved",
              "geographic_completeness": "unverified; union tests do not establish real-world completeness",
              "snapshots": []}
    if derived_dir:
        derived_dir.mkdir(parents=True, exist_ok=True)
    frames = {}
    for year in YEARS:
        path = source_dir / f"India-State-Districts-{year}.parquet"
        source = gpd.read_parquet(path)
        assert source.crs is not None, path
        assert not source.geometry.isna().any() and not source.geometry.is_empty.any(), path
        frame = source.to_crs("OGC:CRS84")
        field = "Admin Divi" if year == 1941 else "State"
        district = "Districts" if year == 1941 else "District"
        invalid = [int(i) for i in frame.index[~frame.geometry.is_valid]]
        frame.geometry = frame.geometry.map(polygonal)
        frames[year] = frame
        frame["group_key"] = frame[field].fillna("__unassigned__")
        groups = []
        features = []
        for label, rows in frame.groupby("group_key", sort=True):
            geometry = union_all(rows.geometry)
            assert geometry.is_valid and not geometry.is_empty
            record = {"source_label": None if label == "__unassigned__" else label,
                      "source_rows": len(rows), "components": len(polygons(geometry)),
                      "area_km2": round(area_km2(geometry), 6),
                      "bounds": list(geometry.bounds),
                      "districts": sorted(str(x) for x in rows[district].dropna().unique())}
            groups.append(record)
            props = {"source_label": record["source_label"], "source_year": year,
                     "source_rows": len(rows), "valid_from": None, "valid_to": None,
                     "geometry_status": "unverified_source_year_dissolve"}
            features.append({"type": "Feature", "properties": props, "geometry": mapping(geometry)})
        coverage = union_all(frame.geometry)
        named = union_all(frame.loc[frame[field].notna(), "geometry"])
        all_groups = [union_all(x.geometry) for _, x in frame.groupby("group_key")]
        reconstructed = union_all(all_groups)
        delta = area_km2(coverage.symmetric_difference(reconstructed))
        assert delta < 1e-6
        overlaps = []
        keys = sorted(frame.group_key.unique())
        for i, first in enumerate(all_groups):
            for j in range(i + 1, len(all_groups)):
                overlap = area_km2(first.intersection(all_groups[j]))
                if overlap > 1e-6:
                    overlaps.append({"a": keys[i], "b": keys[j], "area_km2": round(overlap, 6)})
        unassigned = []
        for index, row in frame.loc[frame[field].isna()].iterrows():
            unassigned.append({"row_index": int(index), "source_id": None if pd.isna(row.Id) else float(row.Id),
                               "district": None if pd.isna(row[district]) else str(row[district]),
                               "bounds": list(row.geometry.bounds),
                               "area_km2": round(area_km2(row.geometry), 6)})
        entry = {"year": year, "filename": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                 "bytes": path.stat().st_size, "source_crs": str(source.crs), "fields": list(source.columns),
                 "group_field": field, "rows": len(frame), "named_groups": int(source[field].nunique()),
                 "null_group_rows": int(source[field].isna().sum()), "invalid_source_rows": invalid,
                 "coverage_components": len(polygons(coverage)),
                 "coverage_area_km2": round(area_km2(coverage), 6),
                 "named_groups_uncovered_source_area_km2": round(area_km2(coverage.difference(named)), 6),
                 "dissolve_source_symmetric_difference_km2": round(delta, 9),
                 "inter_group_overlaps": overlaps, "unassigned_rows": unassigned, "groups": groups,
                 "valid_from": None, "valid_to": None}
        entry["placement_probes"] = []
        for probe in PROBES:
            matched = frame[frame.intersects(Point(probe["longitude"], probe["latitude"]))]
            entry["placement_probes"].append({**probe,
                "matched_labels": [None if pd.isna(x) else str(x) for x in matched[field]],
                "matched_row_indices": [int(x) for x in matched.index]})
        report["snapshots"].append(entry)
        if derived_dir:
            collection = {"type": "FeatureCollection", "features": features}
            (derived_dir / f"source-admin-groups-{year}.geojson").write_text(json.dumps(collection), encoding="utf-8")
            coverage_collection = {"type": "FeatureCollection", "features": [{"type": "Feature",
                "properties": {"source_year": year, "valid_from": None, "valid_to": None,
                               "geometry_status": "source_coverage_only_not_historical_national_outline"},
                "geometry": mapping(coverage)}]}
            (derived_dir / f"source-coverage-{year}.geojson").write_text(json.dumps(coverage_collection), encoding="utf-8")
    before, after = frames[1991], frames[2001]
    old_up = union_all(before.loc[before.State == "Uttar Pradesh", "geometry"])
    new_up_ua = union_all(after.loc[after.State.isin(["Uttar Pradesh", "Uttaranchal"]), "geometry"])
    report["between_census_test"] = {
        "event_id": "uttaranchal-2000", "effective_date": "2000-11-09",
        "legal_source": "https://www.indiacode.nic.in/indiacode/bitstream/123456789/2000/1/A2000-29.pdf",
        "source_1991_has_uttaranchal": bool((before.State == "Uttaranchal").any()),
        "source_2001_uttaranchal_rows": int((after.State == "Uttaranchal").sum()),
        "source_2001_district_labels": sorted(after.loc[after.State == "Uttaranchal", "District"].tolist()),
        "legal_district_label_notes": "Section 3 lists 13 districts. Source labels Garhwal and Uttarkashi differ from Pauri Garhwal and Uttar Kashi in the Act; labels alone do not verify the lines.",
        "old_up_vs_new_up_plus_uttaranchal_symmetric_difference_km2": round(area_km2(old_up.symmetric_difference(new_up_ua)), 6),
        "conclusion": "The creation is visible between snapshots. Neither edition establishes exact geometry on 2000-11-09; the editions are not a shared-edge before/after partition."
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--local-derivatives", type=Path,
                        help="Optional local research files. Source-specific reuse terms still apply.")
    args = parser.parse_args()
    report = inspect(args.source_dir, args.local_derivatives)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps([{k: s[k] for k in ("year", "rows", "named_groups", "null_group_rows", "invalid_source_rows",
                                       "named_groups_uncovered_source_area_km2")} for s in report["snapshots"]], indent=2))


if __name__ == "__main__":
    main()
