#!/usr/bin/env python3
"""Audit original historical archives without assigning or changing their CRS."""

import argparse
import json
from pathlib import Path
import re

import geopandas as gpd
import pandas as pd
import shapely

from constituency_data import ROOT, digest


def normalized(value):
    return re.sub("[^a-z0-9]", "", str(value).lower().replace("&", "and"))


def polygons(geometry):
    valid = shapely.make_valid(geometry)
    if valid.geom_type == "Polygon":
        return valid
    return shapely.union_all([polygons(g) for g in valid.geoms if g.geom_type in ("Polygon", "MultiPolygon", "GeometryCollection")])


def archive(level):
    directory = ROOT / "data/electoral" / ("assembly-constituencies" if level == "ac" else "parliamentary-constituencies") / "eci-statewise"
    paths = sorted(directory.rglob("*.shp"))
    frames = [gpd.read_file(p) for p in paths]
    assert all(f.crs is None for f in frames)
    return gpd.GeoDataFrame(pd.concat(frames, ignore_index=True)), paths


def state_diagnostics(frame, references, identity, source):
    aliases = {"S01": ["Andhra Pradesh", "Telangana"], "S09": ["Jammu & Kashmir", "Ladakh"],
               "S18": ["Odisha"], "S28": ["Uttarakhand"], "U01": ["Andaman & Nicobar"],
               "U03": ["Dadra and Nagar Haveli and Daman and Diu"], "U04": ["Dadra and Nagar Haveli and Daman and Diu"],
               "U05": ["Delhi"], "U07": ["Puducherry"]}
    names = {r.ST_CODE: r.ST_NAME for r in identity.itertuples()}
    rows = []
    # Projection of a diagnostic COPY tests the geographic-degree hypothesis only.
    copy = frame.copy()
    copy.geometry = copy.geometry.map(polygons)
    copy = copy.set_crs(4326, allow_override=True).to_crs(6933)
    copy.geometry = copy.geometry.map(polygons)
    reference = references.to_crs(6933)
    reference.geometry = reference.geometry.map(polygons)
    for code, group in copy.groupby("ST_CODE"):
        if code == "U04":
            continue
        combined = code == "U03"
        if combined:
            group = copy[copy.ST_CODE.isin(["U03", "U04"])]
        selected = reference[reference.ST_NM.map(normalized).isin(map(normalized, aliases.get(code, [names[code]])))]
        assert len(selected), (code, names[code])
        shape, ref = shapely.union_all(group.geometry.array), shapely.union_all(selected.geometry.array)
        overlap = shape.intersection(ref).area
        parts = [shape] if shape.geom_type == "Polygon" else list(shape.geoms)
        holes = [shapely.Polygon(r) for p in parts if p.geom_type == "Polygon" for r in p.interiors]
        rows.append({"source": source, "state_code": "U03+U04" if combined else code, "state_name": names[code],
                     "features": len(group), "area_km2": shape.area / 1e6,
                     "intersection_over_union": overlap / shape.union(ref).area,
                     "source_area_in_reference_share": overlap / shape.area,
                     "reference_area_not_covered_share": ref.difference(shape).area / ref.area,
                     "representative_points_in_reference": sum(ref.covers(g.representative_point()) for g in group.geometry),
                     "within_source_overlap_km2": max(0, (group.area.sum() - shape.area) / 1e6),
                     "within_source_overlap_share": max(0, (group.area.sum() - shape.area) / shape.area),
                     "interior_void_count": len(holes), "interior_void_area_km2": sum(g.area for g in holes) / 1e6})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-gis", type=Path, required=True)
    parser.add_argument("--corrected-ac", type=Path, required=True)
    parser.add_argument("--reconstructed-pc", type=Path, required=True)
    parser.add_argument("--reorganisation", type=Path, required=True)
    parser.add_argument("--roster-pdf", type=Path, required=True)
    parser.add_argument("--roster-text", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    original_ac, ac_paths = archive("ac")
    pc, pc_paths = archive("pc")
    assert len(original_ac) == 4109 and len(pc) == 543
    assert not original_ac.duplicated(["ST_CODE", "AC_NO"]).any()
    assert not pc.duplicated(["ST_CODE", "PC_NO"]).any()
    inventory = {}
    for shp in ac_paths + pc_paths:
        for suffix in (".shp", ".shx", ".dbf"):
            path = shp.with_suffix(suffix)
            relative = path.relative_to(ROOT)
            mirror = args.local_gis / "india-geodata" / relative
            value = digest(path)
            assert value == digest(mirror), relative
            inventory[relative.as_posix()] = value
    corrected = gpd.read_file(args.corrected_ac).to_crs(4326)
    identities = original_ac.drop(columns="geometry").merge(corrected.drop(columns="geometry"),
        on=["ST_CODE", "AC_NO"], how="outer", suffixes=("_archive", "_corrected"), indicator=True)
    assert identities._merge.eq("both").all() and len(identities) == 4109
    assert (identities.AC_NAME_archive.map(normalized) == identities.AC_NAME_corrected.map(normalized)).all()
    identities[["ST_CODE", "AC_NO", "AC_NAME_archive", "AC_NAME_corrected"]].to_csv(args.output / "ac-identity-coverage.csv", index=False)
    provenance = json.loads((ROOT / "data/electoral/results/historical-pc-provenance.json").read_text(encoding="utf-8"))
    assert digest(args.roster_pdf) == provenance["name_variant_source"]["sha256"]
    pages = args.roster_text.read_text(encoding="utf-8").split("\n\f\n")
    names = {str(r.ST_NAME).upper(): r.ST_CODE for r in pc.itertuples()}
    names["DELHI"] = "U05"
    lookup = pc.set_index(["ST_CODE", "PC_NO"])
    # The two variants were also checked visually on physical PDF pages 93 and 99.
    variants = {("S13", 37): "SHOLAPUR", ("S27", 13): "PALAMAU"}
    roster, state = {}, None
    for page in range(86, 100):
        for line in pages[page].splitlines():
            line = line.strip()
            if line in names:
                state = names[line]
                continue
            match = re.match(r"^(\d+)\.\s*(.*)", line)
            if match:
                key = (state, int(match[1]))
                assert key not in roster and key in lookup.index, key
                name = variants.get(key, lookup.loc[key].PC_NAME)
                assert normalized(match[2]).startswith(normalized(name)), key
                roster[key] = {"eci_2004_name": name, "eci_pdf_page": page + 1,
                               "identity_check": "reviewed_spelling_variant" if key in variants else "normalized_name_and_number"}
    assert set(roster) == set(lookup.index)
    reconstructed = gpd.read_parquet(args.reconstructed_pc)
    covered = {(r.state_code, int(r.pc)): "pre2008-pc-reconstructed" for r in reconstructed.itertuples()}
    state_codes = {normalized(r.ST_NAME): r.ST_CODE for r in pc.itertuples()}
    new_path = args.reorganisation / "india-pc-post2000-reconstructed.parquet"
    expanded = gpd.read_parquet(new_path)
    assert len(expanded) == 174 and expanded.geometry.is_valid.all()
    for row in expanded.itertuples():
        key = (state_codes[normalized(row.state)], int(row.pc_no))
        assert key not in covered and key in lookup.index
        covered[key] = "post2000-pc-reconstructed"
    coverage = []
    for row in pc.itertuples():
        key = (row.ST_CODE, int(row.PC_NO))
        coverage.append({"state_code": key[0], "pc_no": key[1], "archive_name": row.PC_NAME,
                         "state_name": row.ST_NAME, **roster[key], "replacement_edition": covered.get(key, ""),
                         "coverage_status": "same_seat_reconstructed_approximate" if key in covered else "reconstruction_gap",
                         "original_geometry_valid": bool(row.geometry.is_valid),
                         "original_validity_reason": shapely.is_valid_reason(row.geometry)})
    table = pd.DataFrame(coverage)
    table.to_csv(args.output / "pc-identity-coverage.csv", index=False)
    table[table.coverage_status.eq("reconstruction_gap")].to_csv(args.output / "pc-reconstruction-gaps.csv", index=False)
    reference_path = ROOT / "data/administrative/states/datameet/Admin2.shp"
    references = gpd.read_file(reference_path)
    diagnostics = state_diagnostics(pc, references, pc, "original_pc_geographic_degree_hypothesis")
    diagnostics += state_diagnostics(corrected, references, pc, "corrected_ac_declared_crs")
    pd.DataFrame(diagnostics).to_csv(args.output / "state-placement-diagnostics.csv", index=False)
    pc_copy = pc.copy()
    pc_copy.geometry = pc_copy.geometry.map(polygons)
    pc_copy = pc_copy.set_crs(4326).to_crs(6933).set_index(["ST_CODE", "PC_NO"])
    comparisons = []
    for row in reconstructed.to_crs(6933).itertuples():
        shape = pc_copy.loc[(row.state_code, int(row.pc))].geometry
        comparisons.append({"state_code": row.state_code, "pc_no": int(row.pc), "pc_name": row.pc_name,
                            "intersection_over_union": shape.intersection(row.geometry).area / shape.union(row.geometry).area,
                            "centroid_distance_km": shape.centroid.distance(row.geometry.centroid) / 1000,
                            "identical_geometry": shape.equals(row.geometry)})
    pd.DataFrame(comparisons).to_csv(args.output / "pc-reconstruction-comparison.csv", index=False)
    topology, placement = [], []
    modern = references.to_crs(6933)
    modern.geometry = modern.geometry.map(polygons)
    state_aliases = {"bihar": "Bihar", "madhyapradesh": "Madhya Pradesh", "uttarpradesh": "Uttar Pradesh",
                     "jharkhand": "Jharkhand", "chhattisgarh": "Chhattisgarh"}
    for period in ("pre2000", "post2000"):
        source = gpd.read_parquet(args.reorganisation / f"india-pc-{period}-reconstructed.parquet")
        assert source.geometry.is_valid.all()
        frame = source.to_crs(6933)
        frame["projection_invalid"] = ~frame.geometry.is_valid
        frame.geometry = frame.geometry.map(polygons)
        for state, group in frame.groupby("state"):
            union = shapely.union_all(group.geometry.array)
            overlap = max(0, group.area.sum() - union.area)
            names = [state_aliases[state]]
            if period == "pre2000" and state in ("bihar", "madhyapradesh"):
                names += ["Jharkhand" if state == "bihar" else "Chhattisgarh"]
            ref = shapely.union_all(modern[modern.ST_NM.isin(names)].geometry.array)
            for seat in group.itertuples():
                placement.append({"edition": period, "state": state, "pc_no": seat.pc_no, "pc_name": seat.pc_name,
                                  "representative_point_in_reference_state": ref.covers(seat.geometry.representative_point()),
                                  "area_in_reference_state_share": seat.geometry.intersection(ref).area / seat.geometry.area})
            topology.append({"edition": period, "state": state, "seats": len(group),
                             "source_invalid_geometries": 0,
                             "projection_only_repairs_for_area_diagnostics": int(group.projection_invalid.sum()),
                             "overlap_km2": overlap / 1e6, "overlap_share": overlap / union.area})
    pd.DataFrame(topology).to_csv(args.output / "reorganisation-topology.csv", index=False)
    pd.DataFrame(placement).to_csv(args.output / "reorganisation-placement.csv", index=False)
    result = {"checked_on": "2026-11-29", "code_sha256": digest(__file__),
              "original_component_hashes": inventory,
              "originals_unchanged_and_identical_to_india_gis": True,
              "reference_component_hashes": {p.name: digest(p) for p in reference_path.parent.glob("Admin2.*")},
              "reference_url": "https://github.com/datameet/maps/tree/master/States",
              "identity_source": provenance["name_variant_source"],
              "roster_text_sha256": digest(args.roster_text),
              "corrected_ac_identity_matches": 4109, "corrected_ac_identity_missing": 0,
              "corrected_ac_source_sha256": digest(args.corrected_ac),
              "corrected_ac_jk_missing_numbers_relative_to_87_seat_roster": [74, *range(78, 88)],
              "sangha": "Nonterritorial seat; retained in identity count, excluded from zonal extraction.",
              "original_ac_bounds": original_ac.total_bounds.tolist(), "original_pc_bounds": pc.total_bounds.tolist(),
              "original_pc_invalid_geometries": int((~pc.geometry.is_valid).sum()),
              "pc_2004_roster_matches": len(roster), "pc_2004_spelling_variants": len(variants),
              "existing_reconstructed_pc": len(reconstructed), "additional_existing_post2000_pc": len(expanded),
              "post2000_reconstruction_coverage": len(covered), "post2000_reconstruction_gaps": 543 - len(covered),
              "pre2000_up_missing_pc_numbers": [1, 2, 3, 4, 85],
              "decision": "Original PC coordinates are broadly geographic, not the displaced AC coordinates. Datum, seat-level positional accuracy and island discrepancies remain unresolved; no CRS-only derivative or original-archive nightlights published.",
              "limitations": ["Corrected AC and reconstructed PC polygons are approximate research geometry, not exact or certified replacements.",
                              "Current state outlines test placement only. Reference noncoverage and interior voids are not established historical boundary gaps; coastline, water and vintage differ.",
                              "Area diagnostics repair projected copies where projection creates numerical ring defects. Published geographic geometry remains unchanged.",
                              "The 2004 roster establishes that numbering framework, not a blanket date range for every state. Pre-1977, transition-year 2000 and post-2008 use require separate evidence.",
                              "Pre-2008 AC means a source vintage, not a uniform 1976 framework. Uttarakhand's 70-seat map cannot reconstruct the earlier 22 hill segments."]}
    result["files"] = {p.name: {"sha256": digest(p), "bytes": p.stat().st_size} for p in sorted(args.output.glob("*.csv"))}
    (args.output / "audit.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("corrected_ac_identity_matches", "pc_2004_roster_matches", "post2000_reconstruction_coverage", "post2000_reconstruction_gaps", "original_pc_invalid_geometries")}))


if __name__ == "__main__":
    main()
