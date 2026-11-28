"""Independently check Goa's identities, component conservation and research screening."""
import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import Transformer
import shapely

from constituency_data import ROOT, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    evidence = ROOT / "data/electoral/historical-review/goa-2004"
    provenance = json.loads((evidence / "provenance.json").read_text(encoding="utf-8"))
    for name, item in provenance["inputs"].items():
        assert digest(evidence / name) == item["sha256"]
    assert digest(evidence / "map-registration-diagnostic.json") == provenance["map_registration_sha256"]
    registration = json.loads((evidence / "map-registration-diagnostic.json").read_text(encoding="utf-8"))
    controls_array = np.asarray([row[1:] for row in registration["controls"]], dtype=float)
    pixels = np.column_stack([controls_array[:, :2], np.ones(len(controls_array))])
    transform = Transformer.from_crs(4326, registration["fit_crs"], always_xy=True)
    locations = np.column_stack(transform.transform(controls_array[:, 2], controls_array[:, 3]))
    fitted = registration["fitted_indices"]
    affine = np.linalg.lstsq(pixels[fitted], locations[fitted], rcond=None)[0]
    residuals = np.linalg.norm(pixels @ affine - locations, axis=1)
    assert np.allclose(residuals, registration["residual_metres"], rtol=1e-7, atol=1e-5)
    held_out = registration["held_out_indices"]
    assert set(fitted).isdisjoint(held_out) and set(fitted + held_out) == set(range(len(pixels)))
    frame = gpd.read_parquet(args.build / "india-pc-goa-2004-research.parquet").set_index("pc_no")
    geojson = gpd.read_file(args.build / "india-pc-goa-2004-research.geojson").set_index("pc_no")
    assert frame.index.is_unique and set(frame.index) == {1, 2}
    assert frame.pc_name.to_dict() == {1: "Panaji", 2: "Mormugao"}
    assert frame.verified_election_year.eq(2004).all()
    assert frame.is_valid.all() and not frame.is_empty.any()
    assert all(frame.loc[i, "geometry"].equals_exact(geojson.loc[i, "geometry"], 1e-12) for i in [1, 2])
    source = gpd.read_parquet(evidence / "source-talukas.parquet").set_index("sd_name")
    offshore = gpd.read_parquet(evidence / "source-offshore.parquet")
    reference = gpd.read_parquet(evidence / "reference-talukas.parquet")
    # This independent list comes from the Gazette, rather than the build mapping.
    expected = {1: ["Pernem", "Bardez", "Tiswadi", "Bicholim", "Satari"],
                2: ["Ponda", "Mormugao", "Salcete", "Sanguem", "Quepem", "Canacona"]}
    soi_names = {1: ["PERNEM", "BARDEZ", "TISWADI", "DICHOLI", "SATARI"],
                 2: ["PONDA", "MORMUGAO", "SASASHTI", "SANGUEM", "QUEPEM", "KANKON"]}
    composition = pd.read_csv(evidence / "membership.csv")
    assert not composition.ac_no.duplicated().any()
    assert composition.groupby("pc_no").ac_no.apply(list).to_dict() == {1: list(range(1, 20)), 2: list(range(20, 41))}
    checks = []
    for pc in [1, 2]:
        assert set(composition.loc[composition.pc_no.eq(pc), "taluka"]) == set(expected[pc])
        candidate = frame.loc[pc, "geometry"]
        components = source.loc[expected[pc]].geometry.tolist()
        unchanged = shapely.union_all(components)
        if pc == 2:
            old_island = min(shapely.get_parts(source.loc["Mormugao", "geometry"]), key=lambda g: g.centroid.x)
            required = unchanged.difference(old_island).union(offshore.geometry.union_all())
        else:
            required = unchanged
        difference = candidate.symmetric_difference(required).area
        assert difference < 1e-12, (pc, difference)
        a = gpd.GeoSeries([candidate], crs=4326).to_crs(32643).iloc[0]
        b = reference[reference.TEHSIL.isin(soi_names[pc])].to_crs(32643).geometry.union_all()
        iou = a.intersection(b).area / a.union(b).area
        checks.append({"pc_no": pc, "pc_name": frame.loc[pc, "pc_name"],
                       "ac_count": int(composition.pc_no.eq(pc).sum()), "taluka_count": len(expected[pc]),
                       "area_km2": a.area / 1e6, "source_reconstruction_difference_square_degrees": difference,
                       "soi_iou": iou, "soi_centroid_distance_km": a.centroid.distance(b.centroid) / 1000,
                       "candidate_outside_soi_km2": a.difference(b).area / 1e6,
                       "soi_outside_candidate_km2": b.difference(a).area / 1e6,
                       "parts": len(shapely.get_parts(candidate))})
        # A broad placement screen only. Do not interpret this as survey accuracy.
        assert iou > 0.90
    projected = frame.to_crs(32643)
    overlap = projected.geometry.iloc[0].intersection(projected.geometry.iloc[1]).area
    assert overlap < 1e-4
    islands = []
    for row in offshore.itertuples():
        assert frame.loc[2, "geometry"].covers(row.geometry)
        assert frame.loc[1, "geometry"].intersection(row.geometry).area == 0
        islands.append({"source_objectid": int(row.objectid), "bounds": list(row.geometry.bounds),
                        "area_km2": gpd.GeoSeries([row.geometry], crs=4326).to_crs(32643).area.iloc[0] / 1e6})
    # Include named detached components required by the historical schedule.
    controls = [("Panaji", 73.82159, 15.49411, 1), ("Ponda", 74.00597, 15.39921, 2),
                ("Usgao", 74.064959, 15.4445175, 2), ("Pequene", 73.796, 15.376, 2),
                ("Sao Jacinto", 73.8635, 15.406, 2), ("Anjadip", 74.114, 14.757, 2)]
    for name, lon, lat, pc in controls:
        assert frame.loc[pc, "geometry"].covers(shapely.Point(lon, lat)), name
    assert frame.geometry.iloc[0].centroid.y > frame.geometry.iloc[1].centroid.y
    report = {"checked_on": "2026-11-29", "code_sha256": digest(__file__),
              "build_code_sha256": digest(ROOT / "scripts/build-goa-historical-pc.py"),
              "provenance_sha256": digest(evidence / "provenance.json"),
              "boundary_sha256": digest(args.build / "india-pc-goa-2004-research.parquet"),
              "screening_scope": "Historical identity and broad geographic screening of approximate research land footprints",
              "not_established": ["certified boundary accuracy", "exact 2004 coastline", "sub-kilometre positional accuracy", "legal marine jurisdiction"],
              "independent_reference": "Official 1989 order and 2001 Census maps; separate SOI and coastal source checks",
              "shared_lineage_warning": "Census maps and research vectors may share base-map lineage; this is not an independent survey.",
              "checks": checks, "overlap_square_metres": overlap, "offshore_components": islands,
              "named_location_checks": [c[0] for c in controls],
              "held_out_registration_residual_metres": residuals[held_out].tolist(),
              "limitations": provenance["limitations"],
              "geometry_review": "passed_research_screening",
              "nightlights_review": "See the separate packaged verification.json"}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"geometry_review": report["geometry_review"], "checks": checks}))


if __name__ == "__main__":
    main()
