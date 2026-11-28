"""Inspect existing candidates without changing or publishing boundary geometry."""

import argparse
import hashlib
import json
from pathlib import Path

import geopandas as gpd
from shapely import make_valid, union_all


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def union(frame):
    return union_all(frame.geometry.map(make_valid))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--admin-releases", type=Path, required=True)
    parser.add_argument("--pc-parquet", type=Path, required=True)
    parser.add_argument("--reef-zip", type=Path, required=True)
    parser.add_argument("--historical-topology", type=Path, required=True)
    parser.add_argument("--eci-states", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    candidates = gpd.read_parquet(args.pc_parquet).to_crs(6933)
    groups = {
        "Baramulla": ("01:01", "Jammu and Kashmir", ["Kupwara", "Baramula"]),
        "Jammu": ("01:06", "Jammu and Kashmir", ["Jammu", "Rajauri", "Punch"]),
        "Ladakh": ("01:04", "Jammu and Kashmir", ["Ladakh", "Leh (Ladakh)", "Kargil"]),
        "Lakshadweep": ("31:01", "Lakshadweep", None),
        "Daman and Diu": ("25:01", None, ["Daman", "Diu"]),
        "Pondicherry": ("34:01", "Pondicherry", None),
        "Andaman and Nicobar Islands": ("35:01", "Andaman and Nicobar Islands", None),
    }
    report = {
        "date": "2026-11-29",
        "purpose": "Source screening only; no boundary accepted or geometry exported.",
        "method": "EPSG:6933 area and centroid comparisons; make_valid in memory only.",
        "interpretation": (
            "IoU measures agreement, not accuracy. Candidate and reference sources may "
            "share lineage. District unions require historical legal verification."
        ),
        "candidate_sha256": digest(args.pc_parquet),
        "flame_inputs": [],
        "flame_checks": [],
        "reef_input": {"filename": args.reef_zip.name, "sha256": digest(args.reef_zip)},
        "reef_checks": [],
    }
    for year in (1981, 1991, 2001):
        path = args.admin_releases / "historical" / f"India-State-Districts-{year}.parquet"
        data = gpd.read_parquet(path)
        report["flame_inputs"].append({
            "year": year, "filename": path.name, "sha256": digest(path),
            "rows": len(data), "crs": str(data.crs),
        })
        for name, (key, state, districts) in groups.items():
            mask = data.State.eq(state) if state else data.District.isin(districts)
            if state and districts:
                mask &= data.District.isin(districts)
            selected = data.loc[mask].copy()
            if selected.empty:
                raise ValueError(f"Missing reference: {year} {name}")
            invalid = int((~selected.is_valid).sum())
            selected.geometry = selected.geometry.map(make_valid)
            geom = union(selected.to_crs(6933))
            target = candidates.loc[candidates.region_id.eq("pc-datameet2019:" + key)]
            if len(target) != 1:
                raise ValueError(f"Expected one candidate: {key}")
            pc = union(target)
            report["flame_checks"].append({
                "year": year, "seat": name, "candidate_id": "pc-datameet2019:" + key,
                "district_names": selected.District.tolist(), "source_rows": len(selected),
                "invalid_source_rows": invalid,
                "union_components": len(getattr(geom, "geoms", [geom])),
                "union_area_km2": round(geom.area / 1e6, 6),
                "candidate_area_km2": round(pc.area / 1e6, 6),
                "iou": round(geom.intersection(pc).area / geom.union(pc).area, 8),
                "centroid_distance_km": round(geom.centroid.distance(pc.centroid) / 1000, 6),
            })
    uri = "zip://" + str(args.reef_zip.resolve())
    for layer in gpd.list_layers(uri).name:
        data = gpd.read_file(uri, layer=layer)
        land = data.loc[data.LAND.eq(1)].copy()
        land.geometry = land.geometry.map(make_valid)
        report["reef_checks"].append({
            "layer": layer, "rows": len(data), "crs": str(data.crs),
            "year_values": sorted(data.Year.dropna().unique().tolist()),
            "land_rows": len(land), "invalid_source_rows": int((~data.is_valid).sum()),
            "land_area_km2": round(land.to_crs(6933).area.sum() / 1e6, 6),
        })
    topo = gpd.read_file(args.historical_topology)
    topo_hash = digest(args.historical_topology)
    # TopoJSON decodes to longitude/latitude. This in-memory interpretation is
    # for screening and does not verify the source datum or change its file.
    topo = topo.set_crs(4326).to_crs(6933)
    soi_path = args.admin_releases / "districts" / "SOI_Districts.parquet"
    soi = gpd.read_parquet(soi_path).to_crs(6933)
    report["historical_candidate"] = {
        "filename": args.historical_topology.name, "sha256": topo_hash,
        "rows": len(topo), "unique_ids": topo.id.nunique(),
        "invalid_rows": int((~topo.is_valid).sum()),
        "coordinate_interpretation": "Longitude/latitude interpreted as WGS84 for diagnostics only.",
        "soi_sha256": digest(soi_path),
        "eci_inputs": [], "seat_checks": [], "reference_checks": [],
    }
    hist = report["historical_candidate"]
    for state, eci, census, numbers in [
        ("GA", "S05", "30", [1, 2]), ("DL", "U05", "07", range(1, 8)),
        ("UT", "S28", "05", range(1, 6)), ("JK", "S09", "01", [1, 4, 6]),
        ("AN", "U01", "35", [1]), ("DD", "U04", "25", [1]),
        ("LD", "U06", "31", [1]), ("PY", "U07", "34", [1]),
    ]:
        path = args.eci_states / eci / f"{eci}_PC.shp"
        hist["eci_inputs"].append({
            "state": eci,
            "files": {f.name: digest(f) for f in sorted(path.parent.glob(path.stem + ".*"))},
        })
        original = gpd.read_file(path).set_crs(4326, allow_override=True).to_crs(6933)
        for number in numbers:
            seat = topo.loc[topo.id.eq(f"{state}-{number}")].iloc[0]
            geom = make_valid(seat.geometry)
            old = union(original.loc[original.PC_NO.astype(int).eq(number)])
            row = {
                "id": seat.id, "name": seat["name"],
                "source_valid": bool(seat.geometry.is_valid),
                "area_km2": round(geom.area / 1e6, 6),
                "components": len(getattr(geom, "geoms", [geom])),
                "original_eci_iou": round(geom.intersection(old).area / geom.union(old).area, 8),
                "original_centroid_km": round(geom.centroid.distance(old.centroid) / 1000, 6),
            }
            if state in {"JK", "AN", "DD", "LD", "PY"}:
                reference = union(candidates.loc[
                    candidates.region_id.eq(f"pc-datameet2019:{census}:{number:02}")
                ])
                row["datameet_iou"] = round(
                    geom.intersection(reference).area / geom.union(reference).area, 8
                )
            hist["seat_checks"].append(row)
    for key, lgd, names in [
        ("GA", 30, None), ("DL", 7, None), ("UT", 5, None),
        ("DD", 38, ["DAMAN", "DIU"]),
        ("JK-1", 1, ["BARAMULA", "BANDIPURA", "KUPWARA"]),
        ("JK-6", 1, ["JAMMU", "RAJAURI", "PUNCH", "SAMBA"]),
        ("LD", 31, None), ("AN", 35, None), ("PY", 34, None),
    ]:
        chosen = topo.loc[topo.id.eq(key) if "-" in key else topo.state_code.eq(key)]
        geom = union(chosen)
        reference = soi.loc[soi.State_LGD.eq(lgd)]
        if names:
            reference = reference.loc[reference.District_C.isin(names)]
        ref = union(reference)
        hist["reference_checks"].append({
            "id": key, "reference_districts": reference.District_C.tolist(),
            "iou": round(geom.intersection(ref).area / geom.union(ref).area, 8),
            "centroid_km": round(geom.centroid.distance(ref.centroid) / 1000, 6),
            "candidate_area_km2": round(geom.area / 1e6, 6),
            "reference_area_km2": round(ref.area / 1e6, 6),
            "within_candidate_overlap_km2": round(chosen.area.sum() / 1e6 - geom.area / 1e6, 6),
        })
    # Verify read-only handling of the source files after all calculations.
    assert digest(args.pc_parquet) == report["candidate_sha256"]
    assert digest(args.reef_zip) == report["reef_input"]["sha256"]
    for entry in report["flame_inputs"]:
        assert digest(args.admin_releases / "historical" / entry["filename"]) == entry["sha256"]
    assert digest(args.historical_topology) == topo_hash
    assert digest(soi_path) == hist["soi_sha256"]
    for entry in hist["eci_inputs"]:
        for name, expected in entry["files"].items():
            assert digest(args.eci_states / entry["state"] / name) == expected
    args.output.write_bytes((json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    print(f"Recorded {len(report['flame_checks'])} district-union comparisons and "
          f"{len(report['reef_checks'])} reef layers; "
          f"{len(hist['seat_checks'])} historical candidates screened; source hashes unchanged.")


if __name__ == "__main__":
    main()
