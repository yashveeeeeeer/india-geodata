"""Independently check identity, unchanged geometry, placement and map controls."""
import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pymupdf
from shapely.geometry import LineString
from shapely.ops import unary_union

from constituency_data import ROOT, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--census-pdf", type=Path, required=True)
    parser.add_argument("--district-list-pdf", type=Path, required=True)
    parser.add_argument("--election-report-pdf", type=Path, required=True)
    args = parser.parse_args()
    evidence = ROOT / "data/electoral/historical-review/hardwar-2004"
    provenance = json.loads((evidence / "provenance.json").read_text(encoding="utf-8"))
    for path, reference in zip([args.district_list_pdf, args.election_report_pdf, args.census_pdf], provenance["sources"]):
        assert digest(path) == reference["sha256"]
    district_doc = pymupdf.open(args.district_list_pdf)
    district_text = district_doc[1].get_text()
    member = pd.read_csv(evidence / "membership.csv")
    assert member.ac_no.tolist() == list(range(19, 28)) and not member.split_ac.any()
    assert member.pc_no.eq(5).all() and member.state_code.eq("S28").all()
    assert "Hardwar" in district_doc[0].get_text()
    report_doc = pymupdf.open(args.election_report_pdf)
    for row in member.itertuples():
        assert row.ac_name.casefold() in district_text.casefold()
        assert row.ac_name.casefold() in report_doc[row.physical_pdf_page - 1].get_text().casefold()
    census = pymupdf.open(args.census_pdf)
    text = " ".join(census[16].get_text().split())
    assert "No jurisdictional changes have taken place in the district during 2001 to 2011." in text
    boundary = args.build / "india-pc-hardwar-2004-research.parquet"
    frame = gpd.read_parquet(boundary)
    geojson = gpd.read_file(boundary.with_suffix(".geojson"))
    source = gpd.read_parquet(evidence / "hardwar-source-district.parquet")
    assert len(frame) == len(geojson) == len(source) == 1
    assert frame.is_valid.all() and frame.crs.to_epsg() == 4326
    assert frame.geometry.iloc[0].wkb == source.geometry.iloc[0].wkb == geojson.geometry.iloc[0].wkb
    assert frame.pc11_state_id.iloc[0] == "05" and frame.pc11_district_id.iloc[0] == "068"
    candidate = frame.to_crs(32643).geometry.iloc[0]
    reference = gpd.read_parquet(evidence / "hardwar-reference-district.parquet").to_crs(32643).geometry.union_all()
    controls = pd.read_csv(evidence / "hardwar-map-controls.csv")
    places = gpd.read_parquet(evidence / "hardwar-reference-places.parquet").set_index("HAB_ID").loc[controls.hab_id].to_crs(32643)
    xy = np.column_stack([places.geometry.x, places.geometry.y])
    design = np.column_stack([controls.pdf_x, controls.pdf_y, np.ones(len(controls))])
    fit = controls.role.eq("fit").to_numpy()
    assert fit.sum() == 6 and (~fit).sum() == 11
    coefficients = np.linalg.lstsq(design[fit], xy[fit], rcond=None)[0]
    residuals = np.linalg.norm(design @ coefficients - xy, axis=1)
    assert np.allclose(residuals, controls.residual_m, rtol=1e-10, atol=1e-7)
    prior = json.loads((evidence / "hardwar-independent-map-check.json").read_text(encoding="utf-8"))
    assert np.allclose(coefficients, prior["coefficients"], rtol=1e-10, atol=1e-7)
    paths = census[2].get_drawings()
    segments = []
    for index in prior["map_stroke_indices"]:
        path = paths[index]
        assert path["color"] == (0, 0, 0) and 1.4 < path["width"] < 2.0
        for kind, start, end in path["items"]:
            assert kind == "l"
            coordinates = np.array([[start.x, start.y, 1], [end.x, end.y, 1]]) @ coefficients
            segments.append(LineString(coordinates))
    map_lines = unary_union(segments)
    def points(line):
        parts = list(line.geoms) if hasattr(line, "geoms") else [line]
        return [part.interpolate(t) for part in parts
                for t in np.linspace(0, part.length, max(2, int(part.length / 100) + 1))]
    map_distance = [p.distance(candidate.boundary) for p in points(map_lines)]
    polygon_distance = [p.distance(map_lines) for p in points(candidate.boundary)]
    comparison = prior["geometry_checks"]["shrug_2011"]
    assert np.isclose(np.percentile(map_distance, 95), comparison["map_to_candidate_p95_m"])
    assert np.isclose(np.percentile(polygon_distance, 95), comparison["candidate_to_map_p95_m"])
    point_checks = [{"hab_id": int(row.hab_id), "name": row.name,
                     "inside": bool(candidate.covers(point)),
                     "distance_to_polygon_m": float(point.distance(candidate))}
                    for row, point in zip(controls.itertuples(), places.geometry)]
    iou = candidate.intersection(reference).area / candidate.union(reference).area
    centroid = candidate.centroid.distance(reference.centroid)
    assert np.isclose(iou, prior["geometry_checks"]["shrug_soi"]["iou"])
    assert np.isclose(centroid, prior["geometry_checks"]["shrug_soi"]["centroid_distance_m"])
    assert iou > .93 and centroid < 1000
    report = {
        "checked_on": "2026-11-29", "geometry_review": "passed_research_screening",
        "code_sha256": digest(__file__),
        "build_code_sha256": digest(ROOT / "scripts/build-hardwar-historical-pc.py"),
        "provenance_sha256": digest(evidence / "provenance.json"),
        "boundary_sha256": digest(boundary), "seat_count": 1, "verified_election_year": 2004,
        "original_source_coordinates_unchanged": True, "geojson_parquet_geometry_equality": True,
        "official_district_ac_members": 9, "district_jurisdiction_unchanged_2001_2011": True,
        "source_identifiers": {"pc11_state_id": "05", "pc11_district_id": "068"},
        "invalid_geometries": 0, "area_km2_equal_area": float(frame.to_crs(6933).area.iloc[0] / 1e6),
        "official_tabulated_district_area_km2": 2360.20,
        "soi_iou": float(iou), "soi_centroid_distance_m": float(centroid),
        "map_registration_candidate_not_used": True,
        "map_registration_heldout_count": 11,
        "map_registration_heldout_rmse_m": float(np.sqrt(np.mean(residuals[~fit] ** 2))),
        "map_registration_heldout_max_m": float(residuals[~fit].max()),
        "habitation_checks": point_checks,
        "map_comparison": prior["geometry_checks"]["shrug_2011"],
        "manual_review": "Census map symbols, outline and district identity reviewed separately from the candidate build.",
        "limitations": provenance["limitations"],
        "scope": "2004 identity on a fixed later district research footprint. Not exact historical surveying or a seamless national partition.",
    }
    (evidence / "geometry-verification.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ["geometry_review", "area_km2_equal_area", "soi_iou", "map_registration_heldout_rmse_m"]}))


if __name__ == "__main__":
    main()
