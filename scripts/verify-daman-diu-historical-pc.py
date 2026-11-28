"""Separately check identity, source conservation, map placement and detached components."""
import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import Transformer
import shapely

from constituency_data import ROOT, digest

EVIDENCE = ROOT / "data/electoral/historical-review/daman-diu-2004"
STEM = "india-pc-daman-diu-2004-research"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    provenance = json.loads((EVIDENCE / "provenance.json").read_text(encoding="utf-8"))
    for name, item in provenance["inputs"].items():
        assert digest(EVIDENCE / name) == item["sha256"], name
    frame = gpd.read_parquet(args.build / (STEM + ".parquet"))
    geojson = gpd.read_file(args.build / (STEM + ".geojson"))
    assert len(frame) == len(geojson) == 1
    assert frame.state_code.iloc[0] == "U04" and frame.pc_no.iloc[0] == 1
    assert frame.pc_name.iloc[0] == "Daman & Diu" and frame.verified_election_year.iloc[0] == 2004
    assert frame.crs.to_epsg() == geojson.crs.to_epsg() == 4326
    assert frame.is_valid.all() and not frame.is_empty.any()
    candidate = frame.geometry.iloc[0]
    assert candidate.equals_exact(geojson.geometry.iloc[0], 1e-12)
    source = gpd.read_parquet(EVIDENCE / "source-districts.parquet")
    fort = gpd.read_parquet(EVIDENCE / "source-fort.parquet")
    coast = gpd.read_parquet(EVIDENCE / "reference-simbor-coast.parquet")
    membership = pd.read_csv(EVIDENCE / "membership.csv")
    assert set(source.District) == set(membership.district) == {"DAMAN", "DIU"}
    assert membership.state_code.eq("U04").all() and membership.pc_no.eq(1).all()
    assert set(coast.objectid) == set(range(7084, 7091)) and len(fort) == 1
    # Reconstruct the expected extent separately from the production script.
    whole_districts = source.geometry.union_all()
    required = whole_districts.union(coast.loc[coast.objectid.eq(7088), "geometry"].iloc[0])
    difference = candidate.symmetric_difference(required).area
    assert difference < 1e-12
    assert whole_districts.difference(candidate).area < 1e-12
    assert source.geometry.iloc[0].intersection(source.geometry.iloc[1]).area == 0
    parts = list(shapely.get_parts(candidate))
    assert len(parts) == 4
    components = []
    for part in parts:
        if part.centroid.x > 72:
            name = "Daman"
        elif part.centroid.x < 71.1:
            name = "Diu and Ghoghla"
        elif part.centroid.x < 71.15:
            name = "Simbor western bank envelope"
        else:
            name = "Simbor offshore envelope and fort"
        components.append({"name": name, "bounds": list(part.bounds),
                           "area_km2": gpd.GeoSeries([part], crs=4326).to_crs(6933).area.iloc[0] / 1e6})
    assert len({p["name"] for p in components}) == 4
    for island in coast.geometry:
        assert island.difference(candidate).area < 1e-12
    projected = frame.to_crs(32642).geometry.iloc[0]
    supplement = gpd.GeoSeries([candidate.difference(whole_districts)], crs=4326).to_crs(32642).area.iloc[0]
    assert 0 < supplement < 1000

    grid_controls = json.loads((EVIDENCE / "map-grid-controls.json").read_text(encoding="utf-8"))
    grids, transforms = {}, {}
    for name, row in grid_controls.items():
        left, top, right, bottom = row["frame_pixels"]
        west, south, east, north = row["extent_lonlat"]
        crs = 32643 if name == "DD04" else 32642
        project = Transformer.from_crs(4326, crs, always_xy=True)
        pix = np.array([[left, top, 1], [right, top, 1], [left, bottom, 1], [right, bottom, 1]])
        ll = np.array([[west, north], [east, north], [west, south], [east, south]])
        xy = np.column_stack(project.transform(ll[:, 0], ll[:, 1]))
        affine = np.linalg.lstsq(pix, xy, rcond=None)[0]
        residuals = []
        for i, x in enumerate(row["internal_grid_pixels"][:2], 1):
            for j, y in enumerate(row["internal_grid_pixels"][2:], 1):
                expected = np.asarray(project.transform(west + (east-west)*i/3, north - (north-south)*j/3))
                residuals.append(float(np.linalg.norm(np.array([x, y, 1]) @ affine - expected)))
        assert max(residuals) < 50  # Grid fit only; not a boundary-accuracy assertion.
        transforms[name] = (affine, crs)
        grids[name] = {"heldout_grid_residual_metres": residuals, "manual_pixel_uncertainty": row["pixel_read_uncertainty"]}
    samples = json.loads((EVIDENCE / "map-boundary-samples.json").read_text(encoding="utf-8"))["map_samples"]
    point_checks = []
    for sample in samples:
        affine, crs = transforms[sample["sheet"]]
        position = np.array([*sample["pixel"], 1]) @ affine
        boundary = frame.to_crs(crs).geometry.iloc[0].boundary
        distance = shapely.Point(position).distance(boundary)
        point_checks.append({"sheet": sample["sheet"], "kind": sample["kind"],
                             "pixel": sample["pixel"], "distance_metres": distance})
    assert len(point_checks) == 66
    # Coarse map screening at 500 m, separately from the stricter source-conservation checks.
    # Every observed residual is reported, including the largest; no sample is discarded.
    assert max(r["distance_metres"] for r in point_checks) < 500
    named = json.loads((EVIDENCE / "named-location-evidence.json").read_text(encoding="utf-8"))
    named_checks = []
    transformer = Transformer.from_crs(4326, 32642, always_xy=True)
    for item in named["points"]:
        point = shapely.Point(item["lon"], item["lat"])
        metric_point = shapely.Point(transformer.transform(item["lon"], item["lat"]))
        distance = metric_point.distance(projected)
        named_checks.append({**item, "covered_by_polygon": candidate.covers(point), "distance_metres": distance})
        # NCSCM publishes an island location, not a surveyed boundary point.
        assert distance < 100
    assert next(p for p in named_checks if p["code"] == "INDD005")["covered_by_polygon"]
    reference = gpd.read_parquet(EVIDENCE / "reference-datameet.parquet").to_crs(6933).geometry.iloc[0]
    metric = frame.to_crs(6933).geometry.iloc[0]
    comparison = {"datameet_iou": metric.intersection(reference).area / metric.union(reference).area,
                  "datameet_area_km2": reference.area / 1e6,
                  "research_extent_area_km2": metric.area / 1e6,
                  "research_outside_datameet_km2": metric.difference(reference).area / 1e6,
                  "datameet_outside_research_km2": reference.difference(metric).area / 1e6,
                  "interpretation": "Different tidal extent plus Simbor and Pani Kotha coverage; do not interpret IoU as positional accuracy."}
    report = {"checked_on": "2026-11-29", "code_sha256": digest(__file__),
              "build_code_sha256": digest(ROOT / "scripts/build-daman-diu-historical-pc.py"),
              "provenance_sha256": digest(EVIDENCE / "provenance.json"),
              "boundary_sha256": digest(args.build / (STEM + ".parquet")),
              "geometry_review": "passed_research_screening",
              "screening_scope": "Whole-UT 2004 identity and broad placement of a later generalized research extent, including tidal/water areas",
              "source_conservation_difference_square_degrees": difference,
              "district_overlap_square_degrees": 0, "fort_supplement_square_metres": supplement,
              "components": components, "simbor_coastal_polygons_covered": sorted(coast.objectid.astype(int).tolist()),
              "grid_registration": grids, "boundary_samples": point_checks,
              "maximum_sample_distance_metres": max(r["distance_metres"] for r in point_checks),
              "named_location_checks": named_checks, "comparison": comparison,
              "limitations": provenance["limitations"],
              "not_established": ["exact 2004 coastline", "land-only mask", "legal marine jurisdiction", "certified boundary accuracy"],
              "nightlights_review": "Separate packaged verification required before download publication"}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"geometry_review": report["geometry_review"], "parts": len(parts),
                      "maximum_sample_distance_metres": report["maximum_sample_distance_metres"],
                      "fort_supplement_square_metres": supplement, "named_checks": named_checks}))


if __name__ == "__main__":
    main()
