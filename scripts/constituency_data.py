"""Shared, explicit geometry and pixel rules for constituency data products."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import Window, from_bounds
import shapely

ROOT = Path(__file__).resolve().parents[1]


def digest(path, algorithm="sha256"):
    h = hashlib.new(algorithm)
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(8 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def polygonal(geometry):
    """Repair invalid input, retaining only area-bearing geometry components."""
    g = shapely.make_valid(geometry) if not geometry.is_valid else geometry
    if g.geom_type in ("Polygon", "MultiPolygon"):
        return g
    return shapely.union_all([polygonal(p) for p in g.geoms
                              if p.geom_type in ("Polygon", "MultiPolygon", "GeometryCollection")])


def prepare_boundaries(ac_path, output):
    """Keep source identities and editions; never infer vintage from data years."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    districts = gpd.read_file(ROOT / "data/administrative/districts/census-2011/2011_Dist.shp")
    ac = gpd.read_parquet(ac_path)
    pc = gpd.read_file(ROOT / "data/electoral/parliamentary-constituencies/national/india_pc_2019.shp")
    tables = {}
    tables["district"] = gpd.GeoDataFrame({
        "region_id": districts.censuscode.map(lambda x: f"district-census2011:{int(x):03d}"),
        "source_id": districts.censuscode.astype(str), "region_name": districts.DISTRICT,
        "state_name": districts.ST_NM, "boundary_edition": "district-census2011",
        "geometry": districts.geometry,
    }, crs=districts.crs)
    tables["ac"] = gpd.GeoDataFrame({
        "region_id": [f"ac-susewind2014:{s}:{int(n):03d}" for s, n in zip(ac.state, ac.ac)],
        "source_id": ac.ac.astype(str), "region_name": ac.ac_name,
        "state_name": ac.state, "boundary_edition": "ac-susewind2014",
        "geometry": ac.geometry,
    }, crs=ac.crs)
    tables["pc"] = gpd.GeoDataFrame({
        "region_id": [f"pc-datameet2019:{s}:{int(n):02d}" for s, n in zip(pc.ST_CODE, pc.PC_CODE)],
        "source_id": pc.PC_CODE.astype(str), "region_name": pc.PC_NAME,
        "state_name": pc.ST_NAME, "boundary_edition": "pc-datameet2019",
        "geometry": pc.geometry,
    }, crs=pc.crs)
    audit = {"ac_source_sha256": digest(ac_path), "editions": {}}
    for level, frame in tables.items():
        assert frame.region_id.is_unique and frame.crs is not None
        frame = frame.to_crs(4326)
        frame["geometry_repaired"] = ~frame.geometry.is_valid
        frame["status"] = "computed"
        if level == "district":
            frame.loc[frame.source_id == "0", "status"] = "unassigned_area_not_a_district"
        if level == "ac":
            frame.loc[(frame.state_name == "Sikkim") & (frame.source_id == "32"), "status"] = "excluded_nonterritorial_sangha"
        frame.geometry = frame.geometry.map(polygonal)
        assert frame.geometry.is_valid.all() and not frame.geometry.is_empty.any()
        frame["area_km2"] = frame.to_crs(6933).area / 1e6
        frame.to_parquet(output / f"{level}_boundaries.parquet", index=False)
        frame.drop(columns="geometry").to_csv(output / f"{level}_regions.csv", index=False)
        audit["editions"][level] = {
            "features": len(frame), "repaired": int(frame.geometry_repaired.sum()),
            "excluded": frame.loc[frame.status.str.startswith("excluded"), "region_id"].tolist(),
            "prepared_sha256": digest(output / f"{level}_boundaries.parquet"),
        }
    (output / "boundary-preparation.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    return audit


def integer_window(bounds, transform, width, height):
    w = from_bounds(*bounds, transform=transform)
    c0, r0 = max(0, int(np.floor(w.col_off))), max(0, int(np.floor(w.row_off)))
    c1 = min(width, int(np.ceil(w.col_off + w.width)))
    r1 = min(height, int(np.ceil(w.row_off + w.height)))
    return Window(c0, r0, max(0, c1-c0), max(0, r1-r0))


def polygon_indices(frame, shape, transform):
    """Each polygon is evaluated separately: no last-polygon-wins rasterization."""
    result = []
    for row in frame.itertuples():
        if row.status.startswith("excluded"):
            result.append(np.empty(0, dtype=np.int64))
            continue
        w = integer_window(row.geometry.bounds, transform, shape[1], shape[0])
        if not w.width or not w.height:
            result.append(np.empty(0, dtype=np.int64))
            continue
        inside = geometry_mask([row.geometry], (int(w.height), int(w.width)),
                               rasterio.windows.transform(w, transform), invert=True,
                               all_touched=False)
        rr, cc = np.nonzero(inside)
        result.append((rr + int(w.row_off)) * shape[1] + cc + int(w.col_off))
    return result


def zonal(values, indices, valid=None, threshold=None):
    flat = values.ravel()
    valid_flat = np.isfinite(flat) if valid is None else valid.ravel() & np.isfinite(flat)
    records = []
    for idx in indices:
        v = flat[idx[valid_flat[idx]]].astype(np.float64)
        record = {"grid_pixels": len(idx), "valid_pixels": len(v),
                  "sum": float(v.sum()) if len(v) else np.nan,
                  "mean": float(v.mean()) if len(v) else np.nan,
                  "max": float(v.max()) if len(v) else np.nan}
        if threshold is not None:
            record["sum_gt7"] = float(v[v > threshold].sum()) if len(v) else np.nan
            record["lit_share_gt7"] = float(np.mean(v > threshold)) if len(v) else np.nan
        records.append(record)
    return pd.DataFrame(records)


def independent_pixel_check(values, valid, frame, indices, transform, sample_positions, cache=None):
    """Validate masks with Shapely point-in-polygon, independently of GDAL rasterization."""
    checks = []
    for i in sample_positions:
        row = frame.iloc[i]
        if row.status.startswith("excluded"):
            continue
        key = (hash(row.geometry), values.shape, tuple(transform))
        saved = cache.get(key) if cache is not None else None
        if saved is None:
            w = integer_window(row.geometry.bounds, transform, values.shape[1], values.shape[0])
            rr, cc = np.mgrid[int(w.row_off):int(w.row_off+w.height), int(w.col_off):int(w.col_off+w.width)]
            xx = transform.c + (cc + 0.5) * transform.a
            yy = transform.f + (rr + 0.5) * transform.e
            contained = shapely.contains_xy(row.geometry, xx, yy)
            idx = (rr * values.shape[1] + cc)[contained]
            if cache is not None:
                cache[key] = idx
        else:
            idx = saved
        primary = indices[i]
        differing = np.setxor1d(primary, idx)
        # Rasterio's edge rule may differ only for centres exactly on the boundary.
        rr, cc = np.divmod(differing, values.shape[1])
        xx = transform.c + (cc + 0.5) * transform.a
        yy = transform.f + (rr + 0.5) * transform.e
        unexplained = differing[~shapely.intersects_xy(row.geometry.boundary, xx, yy)]
        assert not len(unexplained), f"Pixel membership mismatch: {row.region_id}"
        values_flat, valid_flat = values.ravel(), valid.ravel()
        independently_summed = float(values_flat[idx[valid_flat[idx]]].astype(np.float64).sum())
        production_summed = float(values_flat[primary[valid_flat[primary]]].astype(np.float64).sum())
        if not len(differing):
            assert np.isclose(independently_summed, production_summed, rtol=1e-12, atol=1e-8)
        checks.append({"region_id": row.region_id, "checked_pixels": len(idx),
                       "boundary_ties": len(differing), "unexplained_differences": len(unexplained),
                       "independent_sum": independently_summed, "production_sum": production_summed})
    return checks
