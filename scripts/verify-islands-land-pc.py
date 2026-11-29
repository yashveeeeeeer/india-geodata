"""Check the fixed OSM land edition against unchanged inputs and external controls."""
import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Point
from shapely import union_all

from constituency_data import ROOT, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--geodoi-root", type=Path, required=True)
    args = parser.parse_args()
    evidence = ROOT / "data/electoral/historical-review/islands-land-2026"
    provenance = json.loads((evidence / "provenance.json").read_text(encoding="utf-8"))
    for name, item in {**provenance["inputs"], **provenance["comparison_references"]}.items():
        assert digest(evidence / name) == item["sha256"]
    path = args.build / "india-pc-islands-land-2026.parquet"
    frame = gpd.read_parquet(path).set_index("state_code")
    geojson = gpd.read_file(path.with_suffix(".geojson")).set_index("state_code")
    assert set(frame.index) == {"U01", "U06"} and frame.is_valid.all()
    assert frame.crs.to_epsg() == 4326 and frame.fixed_boundary_series.all()
    assert frame.verified_election_year.eq(2004).all() and frame.geometry_vintage.eq(2026).all()
    original_checks = json.loads((evidence / "source-geometry-checks.json").read_text(encoding="utf-8"))
    point_reference = pd.read_csv(evidence / "reference-island-points.csv")
    regions = []
    for region, code, count, folder in [
        ("andaman-nicobar", "U01", 292, "AndamanNicobarIslandsshp"),
        ("lakshadweep", "U06", 32, "LakshadweepArchipelagoshp"),
    ]:
        raw = gpd.read_parquet(evidence / f"source-{region}-osm-land.parquet")
        retained = raw.loc[raw.FID.ne(115221)] if code == "U01" else raw
        assert len(retained) == count
        geometry = frame.loc[code].geometry
        assert geometry.equals(union_all(retained.geometry))
        assert geometry.equals(geojson.loc[code].geometry)
        assert len(geometry.geoms) == count
        if code == "U01":
            excluded = raw.loc[raw.FID.eq(115221)].to_crs(32646).geometry.iloc[0]
            assert geometry.bounds[3] < 13.7 and not geometry.intersects(raw.loc[raw.FID.eq(115221)].geometry.iloc[0])
            for key in ["official_NW_point", "official_S_point"]:
                pos = provenance["excluded_feature"][key]
                pt = gpd.GeoSeries([Point(pos["lon"], pos["lat"])], crs=4326).to_crs(32646).iloc[0]
                assert pt.distance(excluded) < 200
        projected = retained.to_crs(6933)
        union = union_all(projected.geometry)
        overlap_m2 = max(0, projected.area.sum() - union.area)
        assert overlap_m2 < 0.01
        control_rows = point_reference.loc[point_reference.region.eq(region)]
        controls = gpd.GeoSeries([Point(r.lon, r.lat) for r in control_rows.itertuples()], crs=4326)
        metric_crs = 32643 if code == "U06" else 32646
        metric_polygon = gpd.GeoSeries([geometry], crs=4326).to_crs(metric_crs).iloc[0]
        distances = controls.to_crs(metric_crs).distance(metric_polygon).to_numpy()
        inhabited = control_rows.habitation.fillna("").str.startswith("Inhabited").to_numpy()
        assert (distances[inhabited] <= 100).all()
        source = next((args.geodoi_root / folder).glob("*poly.shp"))
        alternate = gpd.read_file(source).to_crs(6933).geometry.union_all()
        iou = union.intersection(alternate).area / union.union(alternate).area
        previous = next(r for r in original_checks["regions"] if r["region"] == region)
        assert np.isclose(iou, previous["intersection_over_union"], rtol=1e-12)
        regions.append({"state_code": code, "components": count,
                        "source_coordinate_changes": 0, "source_difference_area_degrees2": geometry.symmetric_difference(union_all(retained.geometry)).area,
                        "overlap_m2": float(overlap_m2), "area_km2": float(union.area / 1e6),
                        "inhabited_directory_rows_checked": int(inhabited.sum()),
                        "inhabited_rows_outside_100m": 0, "geodoi_iou": float(iou),
                        "geodoi_reference_files": {p.name: digest(p) for p in source.parent.glob(source.stem + ".*")}})
    references = gpd.read_parquet(evidence / "reference-ncscm-land.parquet").to_crs(32643)
    osm = gpd.read_parquet(evidence / "source-lakshadweep-osm-land.parquet").to_crs(32643)
    coastline_checks = []
    for row in references.itertuples():
        selected = osm[osm.intersection(row.geometry).area > 1]
        coast = selected.geometry.union_all()
        value = row.geometry.intersection(coast).area / row.geometry.union(coast).area
        expected = next(r for r in original_checks["official_ncscm_closed_land_checks"] if r["island"] == row.island)
        assert np.isclose(value, expected["iou"], rtol=1e-12)
        coastline_checks.append({"island": row.island, "iou": float(value),
                                 "centroid_difference_m": float(row.geometry.centroid.distance(coast.centroid))})
    assert len(coastline_checks) == 9
    lines = gpd.read_parquet(evidence / "reference-kiltan-htl.parquet").to_crs(32643)
    kiltan = osm.loc[osm.FID.eq(84235)].geometry.iloc[0]
    separation = [line.interpolate(f, normalized=True).distance(kiltan.boundary)
                  for item in lines.geometry
                  for line in ([item] if item.geom_type == "LineString" else item.geoms)
                  for f in np.linspace(0, 1, 101)]
    assert np.isclose(np.quantile(separation, .95), original_checks["kiltan_partial_HTL_check"]["p95_m"])
    report = {
        "checked_on": "2026-11-29", "geometry_review": "passed_research_screening",
        "scope": provenance["scope"], "limitations": provenance["limitations"],
        "code_sha256": digest(__file__), "build_code_sha256": digest(ROOT / "scripts/build-islands-land-pc.py"),
        "provenance_sha256": digest(evidence / "provenance.json"), "boundary_sha256": digest(path),
        "source_screening_sha256": digest(evidence / "source-geometry-checks.json"),
        "seat_count": 2, "verified_election_year": 2004, "geometry_vintage": 2026,
        "regions": regions, "official_coastline_checks": coastline_checks,
        "kiltan_partial_line_p95_m": float(np.quantile(separation, .95)),
        "manual_review": "Official small-island map grids and Little Coco reference coordinates checked; unresolved omissions retained.",
        "not_claimed": ["exact historical coastlines", "complete minor-island inventory", "certified boundary accuracy"],
    }
    (evidence / "geometry-verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Two fixed land footprints pass the stated research scope; historical coastlines and small-islet completeness remain unresolved.")


if __name__ == "__main__":
    main()
