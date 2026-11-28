#!/usr/bin/env python3
"""Verify existing reorganisation boundaries and prepare only distinct geometries."""

import argparse
import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

from constituency_data import ROOT, digest

spec = importlib.util.spec_from_file_location("editions", ROOT / "scripts/prepare-nightlights-editions.py")
editions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(editions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boundaries", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--assembly", type=Path, required=True)
    parser.add_argument("--existing-geometry", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    provenance_path = args.evidence / "historical-reorganisation-provenance.json"
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    for name, value in provenance["assembly_source"]["files"].items():
        assert digest(args.assembly.parent / name) == value, name
    for name, value in provenance["input_tables"].items():
        assert digest(args.evidence / name) == value, name
    receipt = json.loads((args.boundaries / "historical-reorganisation-audit.json").read_text(encoding="utf-8"))
    assert receipt["provenance_sha256"] == digest(provenance_path)
    composition = pd.read_csv(args.evidence / "historical-reorganisation-pc-composition.csv", keep_default_na=False)
    assembly = gpd.read_file(args.assembly).to_crs(4326).set_index(["ST_CODE", "AC_NO"])
    assert assembly.index.is_unique
    registry = json.loads((args.existing_geometry / "editions.json").read_text(encoding="utf-8"))
    for entry in registry["editions"]:
        if entry["available"]:
            entry["reuse_original_level"] = "unchanged"
    prepared, mapping, geometry_checks, source_files = [], [], [], {}
    unique, by_wkb, shared = [], {}, 0
    for period in ("pre2000", "post2000"):
        eid = period + "-pc-reconstructed"
        path = args.boundaries / f"india-pc-{period}-reconstructed.parquet"
        assert digest(path) == receipt["files"][path.name]["sha256"]
        source_files[path.name] = {"sha256": digest(path), "bytes": path.stat().st_size}
        frame = gpd.read_parquet(path)
        assert len(frame) == 174 and frame.geometry.is_valid.all()
        assert not frame.duplicated(["state", "pc_no"]).any()
        expected = composition[composition.boundary_edition.eq("pc-" + period)].set_index(["state", "pc_no"])
        assert set(zip(frame.state, frame.pc_no)) == set(expected.index)
        for row in frame.itertuples():
            evidence = expected.loc[(row.state, row.pc_no)]
            assert row.source_assembly_keys == evidence.source_assembly_keys
            assert row.source_assembly_names == evidence.source_assembly_names
            assert (row.first_election_year, row.last_election_year) == (evidence.first_election_year, evidence.last_election_year)
            keys = [(code, int(number)) for code, number in (x.split(":") for x in row.source_assembly_keys.split())]
            source = assembly.loc[keys]
            assert "|".join(source.AC_NAME) == row.source_assembly_names
            union = shapely.union_all(source.geometry.map(editions.repair_area).array)
            difference = row.geometry.symmetric_difference(union).area
            assert difference <= 1e-12
            geometry_checks.append({"edition": eid, "state": row.state, "pc": row.pc_no,
                                    "members": len(keys), "symmetric_difference_square_degrees": difference})
        entry = {"id": eid, "level": "PC", "region": "Selected states",
                 "label": ("1977-1999 -- 174 reconstructed PCs" if period == "pre2000" else "2001-2008 -- 174 reconstructed PCs"),
                 "vintage": "1976 framework " + ("before" if period == "pre2000" else "after") + " the 2000 state reorganisations",
                 "license": provenance["assembly_source"]["terms"], "source_url": provenance["assembly_source"]["url"],
                 "caution": "Approximate research geometry. Fixed-boundary series; election-year applicability is separate."}
        result, _ = editions.prepare(frame, entry, ["state", "pc_no"], "pc_name", "state")
        for row in result.to_dict("records"):
            geometry = row["geometry"]
            fingerprint = shapely.to_wkb(shapely.normalize(geometry))
            index = by_wkb.get(fingerprint)
            if index is None:
                # Equal polygons can retain a different vertex order or collinear vertices.
                index = next((i for i, previous in enumerate(unique) if geometry.equals(previous["geometry"])), None)
            if index is None:
                index = len(unique)
                unique.append({**row, "region_id": f"historical-unique:{index:03d}", "boundary_edition": "historical-unique"})
            else:
                shared += 1
            by_wkb[fingerprint] = index
            mapping.append({"region_id": row["region_id"], "geometry_id": unique[index]["region_id"]})
        dest = args.output / f"{eid}.parquet"
        result.to_parquet(dest, index=False)
        entry.update(available=True, prepared_file=dest.name, prepared_sha256=digest(dest), rows=len(result),
                     computed_regions=len(result), bounds=result.total_bounds.tolist(), source_file=path.name,
                     source_sha256=digest(path))
        prepared.append(entry)
    distinct = gpd.GeoDataFrame(unique, crs=4326)
    path = args.output / "historical-unique.parquet"
    distinct.to_parquet(path, index=False)
    entry = {"id": "historical-unique", "available": True, "prepared_file": path.name,
             "prepared_sha256": digest(path), "bounds": distinct.total_bounds.tolist(), "rows": len(distinct)}
    # Existing entries supply the identical raster crop extent, but are never recalculated.
    registry["editions"].append(entry)
    for name, content in (("editions.json", registry), ("monthly-editions.json", {"editions": [entry]}),
                          ("output-editions.json", {"editions": prepared}), ("reuse-mapping.json", mapping),
                          ("geometry-validation.json", {"checked_on": "2026-11-29", "code_sha256": digest(__file__),
                            "source_files": source_files, "provenance_sha256": digest(provenance_path),
                            "constituencies_checked": len(geometry_checks), "distinct_geometries": len(distinct),
                            "identical_geometry_reuses": shared, "checks": geometry_checks})):
        (args.output / name).write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"checked": len(geometry_checks), "distinct_geometries": len(distinct), "reuses": shared}))


if __name__ == "__main__":
    main()
