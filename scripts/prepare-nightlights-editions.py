#!/usr/bin/env python3
"""Prepare every spatially usable published electoral edition for raster extraction."""

import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from constituency_data import ROOT, digest, polygonal, integer_window
from rasterio import Affine
from rasterio.windows import transform as window_transform


def identifier(value):
    if pd.isna(value):
        raise ValueError("Null constituency identifier")
    if isinstance(value, (float, np.floating)) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def repair_area(geometry):
    if geometry.geom_type in ("MultiPolygon", "GeometryCollection"):
        return shapely.union_all([repair_area(part) for part in geometry.geoms
                                  if part.geom_type in ("Polygon", "MultiPolygon", "GeometryCollection")])
    repaired = shapely.make_valid(geometry) if not geometry.is_valid else geometry
    if repaired.geom_type == "Polygon":
        return repaired
    if repaired.geom_type in ("MultiPolygon", "GeometryCollection"):
        return repair_area(repaired)
    return shapely.Polygon()


def prepare(frame, edition, keys, name, state):
    assert frame.crs is not None
    frame = frame.to_crs(4326).copy()
    assert not frame.geometry.isna().any() and not frame.geometry.is_empty.any()
    display = ~frame.is_constituency if "is_constituency" in frame else pd.Series(False, index=frame.index)
    assert not (frame[keys].isna().any(axis=1) & ~display).any(), "A real seat is missing its identifier"
    frame["_key"] = frame[keys].fillna("display").map(identifier).agg(":".join, axis=1)
    frame["_repaired"] = ~frame.geometry.is_valid
    frame.geometry = frame.geometry.map(repair_area)
    assert frame.geometry.is_valid.all() and not frame.geometry.is_empty.any()
    frame["_excluded"] = False
    if "is_constituency" in frame:
        frame["_excluded"] |= ~frame.is_constituency
    sangha = frame[name].fillna("").str.strip().str.match(r"(?i)^sangha\b")
    frame["_sangha"] = sangha
    frame["_unidentified"] = pd.to_numeric(frame[keys[-1]], errors="coerce").le(0)
    records, lineage = [], []
    for key, group in frame.groupby("_key", sort=True):
        assert group._excluded.nunique() == 1 and group._sangha.nunique() == 1
        names = sorted(n for n in set(group[name].dropna().map(str.strip)) if n)
        if len(group) > 1:
            assert len({n.casefold() for n in names}) <= 1, (edition["id"], key, names)
        geometry = shapely.union_all(group.geometry.array)
        status = "computed"
        if group._excluded.iloc[0]:
            status = "excluded_display_area"
        elif group._sangha.iloc[0]:
            status = "excluded_nonterritorial_sangha"
        elif group._unidentified.iloc[0]:
            status = "excluded_unassigned_seat_code"
        region_id = edition["id"] + ":" + key
        records.append({"region_id": region_id, "source_id": identifier(group[keys[-1]].iloc[0]),
                        "region_name": " | ".join(names),
                        "state_name": identifier(group[state].iloc[0]) if state and pd.notna(group[state].iloc[0]) else edition["region"],
                        "boundary_edition": edition["id"], "geometry_repaired": bool(group._repaired.any()),
                        "status": status, "source_feature_count": len(group), "geometry": geometry})
        for source_row in group.index:
            lineage.append({"source_row": int(source_row), "region_id": region_id})
    result = gpd.GeoDataFrame(records, crs=4326)
    assert result.region_id.is_unique and result.geometry.is_valid.all()
    result["area_km2"] = result.to_crs(6933).area / 1e6
    return result, lineage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-gis", type=Path, required=True)
    parser.add_argument("--electoral-cache", type=Path, required=True)
    parser.add_argument("--original-build", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    published = json.loads((ROOT / "docs/electoral/editions.json").read_text(encoding="utf-8"))
    registry, bounds = [], []
    existing = {"susewind-ac": "ac", "datameet-pc": "pc", "district-census2011": "district"}
    district = {"id": "district-census2011", "level": "District", "region": "India",
                "label": "Census 2011 districts", "vintage": "Census 2011 reference",
                "license": "CC BY 2.5 India", "source_url": "https://github.com/datameet/maps/tree/master/Districts",
                "caution": "640 district codes plus unassigned area code 0.", "downloads": []}
    for edition in [district, *published["editions"]]:
        entry = {k: v for k, v in edition.items() if k not in ("validation",)}
        eid = entry["id"]
        if eid.startswith("eci-archive-"):
            entry.update(available=False, reason="Original archive has no resolved CRS; no raster extraction was attempted.")
            registry.append(entry)
            continue
        lineage = None
        if eid in existing:
            level = existing[eid]
            path = args.original_build / "geometry" / f"{level}_boundaries.parquet"
            frame = gpd.read_parquet(path)
            entry["reuse_original_level"] = level
            entry["input"] = {"kind": "original_build", "path": f"geometry/{level}_boundaries.parquet", "sha256": digest(path)}
        else:
            download = next((d for d in edition["downloads"] if d["format"] == "GeoParquet"), edition["downloads"][0])
            published_copy = None
            if eid.startswith("eci-2026-") and edition.get("original_download_url"):
                # Retain the original input and verify it against the newer prepared download.
                published_copy = download
                original_name = edition["original_download_url"].rsplit("/", 1)[-1]
                recent = json.loads((ROOT / "data/electoral/results/recent-ac-audit.json").read_text())
                original = recent["editions"][eid.removeprefix("eci-2026-")]["files"][original_name]
                download = {"url": edition["original_download_url"], **original}
            filename = download["url"].split("/")[-1]
            if eid in ("lgd-ac", "lgd-pc", "susewind-pc"):
                relative = "indian_admin_boundaries/releases/constituencies/" + filename
                path = args.local_gis / relative
                kind = "local_gis"
            elif eid == "datameet-ac":
                relative = "release/datameet_ac_mixed.zip"
                path = args.electoral_cache / relative
                kind = "electoral_cache"
            elif eid == "datameet-pc-simplified":
                relative = "data/electoral/parliamentary-constituencies/national/india_pc_2019_simplified.geojson"
                path = ROOT / relative
                kind = "repository"
            elif eid == "pre2008-ac":
                relative = "sources/ac_all_final_april_2012.zip"
                path = args.electoral_cache / relative
                kind = "electoral_cache"
            elif eid.startswith("eci-2026-"):
                relative = f"sources/{eid}.geojson"
                path = args.electoral_cache / relative
                kind = "electoral_cache"
            else:
                relative = "release/" + filename
                path = args.electoral_cache / relative
                kind = "electoral_cache"
            assert path.stat().st_size == download["bytes"] and digest(path) == download["sha256"], path
            entry["input"] = {"kind": kind, "path": relative, "sha256": digest(path), "bytes": path.stat().st_size, "url": download["url"]}
            frame = gpd.read_parquet(path) if path.suffix == ".parquet" else gpd.read_file(path)
            entry["source_rows"] = len(frame)
            if eid == "lgd-ac":
                keys, name, state = ["st_code", "ac_no"], "ac_name", "st_name"
            elif eid == "lgd-pc":
                keys, name, state = ["pc_id"], "pc_name", "st_name"
            elif eid == "susewind-pc":
                keys, name, state = ["state", "pc"], "pc_name", "state"
            elif eid == "datameet-pc-simplified":
                keys, name, state = ["st_code", "pc_no"], "pc_name", "st_name"
            elif eid == "pre2008-pc-reconstructed":
                keys, name, state = ["state_code", "pc"], "pc_name", "state"
            elif eid in ("datameet-ac", "pre2008-ac") or eid.startswith("eci-2026-"):
                keys, name, state = ["ST_CODE", "AC_NO"], "AC_NAME", "ST_NAME"
                if eid == "pre2008-ac":
                    state = "ST_CODE"  # The source's State names contain known inconsistencies.
                if eid in ("eci-2026-kerala", "eci-2026-tamil_nadu"):
                    name = "AC_NAME1"
            elif eid == "jk-ac-2022":
                keys, name, state = ["state_id", "seat_id"], "seat_name_en", None
            elif eid == "sikkim-ac-2024":
                keys, name, state = ["ac_num"], "ac_name", None
            else:
                keys, name, state = ["state_ut_code", "ls_seat_code"], "ls_seat_name", "state_ut_name"
            entry["key_columns"] = keys
            frame, lineage = prepare(frame, edition, keys, name, state)
            if published_copy:
                comparison_path = args.electoral_cache / "release" / published_copy["url"].rsplit("/", 1)[-1]
                assert comparison_path.stat().st_size == published_copy["bytes"]
                assert digest(comparison_path) == published_copy["sha256"]
                reference = gpd.read_parquet(comparison_path)
                lookup = frame.set_index("region_id").geometry
                assert len(reference) == len(frame)
                differences = []
                for row in reference.itertuples():
                    key = eid + ":" + identifier(row.ST_CODE) + ":" + identifier(row.AC_NO)
                    differences.append(shapely.symmetric_difference(lookup[key], row.geometry).area)
                assert max(differences) <= 1e-10
                entry["published_geometry_comparison"] = {"url": published_copy["url"], "sha256": published_copy["sha256"],
                    "regions_checked": len(reference), "maximum_symmetric_difference_square_degrees": max(differences)}
        destination = args.output / f"{eid}.parquet"
        frame.to_parquet(destination, index=False)
        frame.drop(columns="geometry").to_csv(args.output / f"{eid}-regions.csv", index=False)
        if lineage is not None:
            pd.DataFrame(lineage).to_csv(args.output / f"{eid}-lineage.csv", index=False)
        entry.update(available=True, prepared_file=destination.name, prepared_sha256=digest(destination),
                     rows=len(frame), computed_regions=int((~frame.status.str.startswith("excluded")).sum()),
                     repaired_regions=int(frame.geometry_repaired.sum()),
                     excluded_regions=frame.loc[frame.status.str.startswith("excluded"), ["region_id", "status"]].to_dict("records"),
                     bounds=frame.total_bounds.tolist())
        assert 65 < entry["bounds"][0] < entry["bounds"][2] < 100
        assert 5 < entry["bounds"][1] < entry["bounds"][3] < 40
        bounds.append(entry["bounds"])
        registry.append(entry)
        print(eid, entry["rows"], "regions;", entry["computed_regions"], "computed", flush=True)
    extent = np.array(bounds)
    bbox = [extent[:, 0].min(), extent[:, 1].min(), extent[:, 2].max(), extent[:, 3].max()]
    native = Affine(0.0041666667, 0, -180.00208525335, 0, -0.0041666667, 75.00208393335001)
    window = integer_window(bbox, native, 86400, 33600)
    payload = {"checked_on": "2026-11-28", "code_sha256": digest(__file__),
               "published_boundary_index_sha256": digest(ROOT / "docs/electoral/editions.json"),
               "geometry_rule": "Repair polygonal copies; union repeated seat keys before extraction; exclude non-seat and Sangha geometry.",
               "editions": registry, "monthly_grid": {"width": int(window.width), "height": int(window.height),
                   "transform": list(window_transform(window, native))[:6], "source_transform": list(native)[:6]}}
    (args.output / "editions.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
