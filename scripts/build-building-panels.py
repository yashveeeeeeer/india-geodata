"""Aggregate WorldPop Google OBT v1 T_0_4 grids to fixed nightlights regions."""
import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import Window

from constituency_data import integer_window, prepare_boundaries
from india_release import digest, manifest, table

LEVELS = ("district", "ac", "pc")
METRICS = {"count": "count", "surface": "surface_m2", "volume": "volume_m3"}
# Priyatikanto et al., Table 1. The GeoTIFF itself has a scale of 1.
MULTIPLIERS = {"count": 1, "surface_m2": 1, "volume_m3": 10}
YEARS = range(2016, 2024)
BASE = "https://data.worldpop.org/repo/prj/Google_OBT_v2_5/v1/T_0_4/IND"


def spans(frame, grid):
    """Store horizontal runs of pixel centres per region, preserving overlaps."""
    rows = []
    for i, feature in enumerate(frame.itertuples()):
        if feature.status != "computed":
            continue
        w = integer_window(feature.geometry.bounds, grid.transform, grid.width, grid.height)
        if not w.width or not w.height:
            continue
        mask = geometry_mask([feature.geometry], (int(w.height), int(w.width)),
                             grid.window_transform(w), invert=True)
        y, x = np.nonzero(np.diff(mask, axis=1, prepend=False, append=False))
        pairs = x.reshape(-1, 2)
        rows.append(np.column_stack((y[::2] + w.row_off, pairs + w.col_off,
                                     np.full(len(pairs), i))).astype("int32"))
    runs = np.vstack(rows)
    return runs[runs[:, 0].argsort()]


def totals(ds, runs, n):
    """Read aligned strips once. Prefix sums make each run a pair of lookups."""
    sums = np.zeros(n, dtype=np.int64)
    counts = np.zeros_like(sums)
    for y in range(0, ds.height, 512):
        start, stop = np.searchsorted(runs[:, 0], [y, y + 512])
        if start == stop:
            continue
        row, left, right, zone = runs[start:stop].T
        arr = ds.read(1, window=Window(0, y, ds.width, min(512, ds.height - y)))
        invalid = arr == ds.nodata
        arr[invalid] = 0
        if arr.min() < 0:
            raise ValueError("Unexpected negative values")
        for values, dest, dtype in ((~invalid, counts, np.int32), (arr, sums, np.int64)):
            prefix = np.empty((len(values), ds.width + 1), dtype=dtype)
            prefix[:, 0] = 0
            np.cumsum(values, axis=1, dtype=dtype, out=prefix[:, 1:])
            np.add.at(dest, zone, prefix[row - y, right] - prefix[row - y, left])
            del prefix
    return sums, counts


def boundaries(geometry):
    audit = json.loads((geometry / "boundary-preparation.json").read_text(encoding="utf-8"))
    if audit["ac_source_sha256"] != "3b37011f4c5eaa5517aaeeca157ba42bb4c9d86834cf296fa1e061dc20b7ea1a":
        raise ValueError("Unexpected assembly constituency edition")
    frames = []
    for level in LEVELS:
        path = geometry / f"{level}_boundaries.parquet"
        if digest(path) != audit["editions"][level]["prepared_sha256"]:
            raise ValueError("Geometry differs from boundary preparation record")
        frames.append(gpd.read_parquet(path))
    frame = pd.concat(frames, ignore_index=True)
    frame = frame.loc[frame.status != "unassigned_area_not_a_district"].reset_index(drop=True)
    if not frame.region_id.is_unique or len(frame) != 5259 or frame.crs.to_epsg() != 4326:
        raise ValueError("Unexpected region editions")
    return frame


def base_table(frame, runs):
    base = frame[["region_id", "region_name", "state_name", "boundary_edition", "status"]].copy()
    base["grid_cells"] = np.bincount(runs[:, 3], runs[:, 2] - runs[:, 1], minlength=len(base)).astype(int)
    return base


def build(source, geometry, cache, out):
    cache.mkdir(exist_ok=True, parents=True)
    frame = boundaries(geometry)
    with rasterio.open(source / "count-2016.tif") as grid:
        spec = grid.shape, grid.transform, grid.crs
        runs = spans(frame, grid)
    base = base_table(frame, runs)
    for metric, field in METRICS.items():
        for year in YEARS:
            path = source / f"{metric}-{year}.tif"
            name = f"ind_buildings_{metric}_{year}_glv2_5_t0_4_C_100m_v1"
            with rasterio.open(path) as ds:
                if spec != (ds.shape, ds.transform, ds.crs) or ds.tags()["TIFFTAG_DOCUMENTNAME"] != name:
                    raise ValueError(path)
                sums, valid = totals(ds, runs, len(base))
                # Independently rasterize a sample from every level on the original grid.
                for i in [0, 640, 4716]:
                    geom = frame.geometry.iloc[i]
                    w = integer_window(geom.bounds, ds.transform, ds.width, ds.height)
                    a = ds.read(1, window=w, masked=True)
                    mask = geometry_mask([geom], a.shape, ds.window_transform(w), invert=True)
                    check = a[mask]
                    if check.count() != valid[i] or int(check.sum()) != sums[i]:
                        raise ValueError((path.name, i))
            if (valid > base.grid_cells).any():
                raise ValueError("Coverage exceeds region size")
            pd.DataFrame({field: pd.array(sums, dtype="Int64"), field + "_cells": valid}).to_parquet(
                cache / f"{metric}-{year}.parquet", index=False)
            print(path.name, int(valid.sum()), flush=True)
    write_panels(base, source, geometry, cache, out)


def write_panels(base, source, geometry, cache, out):
    out.mkdir(exist_ok=True, parents=True)
    sources = [geometry / "boundary-preparation.json"]
    links, panels = [], []
    for year in YEARS:
        panel = base.assign(year=year)
        for metric, field in METRICS.items():
            path = source / f"{metric}-{year}.tif"
            sources.append(path)
            name = f"ind_buildings_{metric}_{year}_glv2_5_t0_4_C_100m_v1"
            links.append(dict(year=year, metric=field, file=path.name, url=f"{BASE}/{metric}/{name}.tif",
                              multiplier=MULTIPLIERS[field], size_bytes=path.stat().st_size))
            panel = panel.join(pd.read_parquet(cache / f"{metric}-{year}.parquet"))
            panel[field] *= MULTIPLIERS[field]
            panel.loc[panel[field + "_cells"].eq(0), field] = pd.NA
        missing = panel[list(METRICS.values())].isna().sum(axis=1)
        panel.loc[missing.between(1, 2), "status"] = "partial_metrics"
        panel.loc[(panel.status == "computed") & (missing == 3), "status"] = "no_coverage"
        panels.append(panel)
    stats = {"source_multipliers": MULTIPLIERS}
    all_years = pd.concat(panels, ignore_index=True)
    for level in LEVELS:
        df = all_years[all_years.region_id.str.startswith(level + "-")].sort_values(["region_id", "year"])
        if df.duplicated(["region_id", "year"]).any():
            raise ValueError("Duplicate region-year")
        table(out / f"buildings-{level}-2016-2023.csv", df)
        stats[level] = {"rows": len(df), "status": df.status.value_counts().to_dict(),
                        "missing_by_metric": df[list(METRICS.values())].isna().sum().to_dict()}
        if level == "district":
            write_preview(df, links)
    table(out / "source-rasters.csv", pd.DataFrame(links))
    manifest(out, sources, stats)


def write_preview(districts, links):
    path = Path("docs/building-change/series.json")
    path.parent.mkdir(exist_ok=True, parents=True)
    regions = {}
    for key, rows in districts.groupby("region_id"):
        if rows.year.tolist() != list(YEARS) or (rows.status != "computed").any():
            raise ValueError(key)
        regions[key] = dict(state=rows.state_name.iloc[0], name=rows.region_name.iloc[0],
                            series=rows[list(METRICS.values())].to_numpy(dtype=int).tolist())
    data = dict(years=list(YEARS), regions=regions, files=links)
    path.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("cache", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--ac", type=Path, help="Prepare the fixed editions from the 2014 AC file")
    args = parser.parse_args()
    if args.ac:
        prepare_boundaries(args.ac, args.geometry)
    build(args.source, args.geometry, args.cache, args.out)
