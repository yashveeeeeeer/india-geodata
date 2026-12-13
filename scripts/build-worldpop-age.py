"""Aggregate the 2025 WorldPop R2025A 1 km India age and sex grids."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask, geometry_window

from india_release import digest, districts, gis, manifest, table

BASE = "https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2025/IND/v1/1km_ua/constrained/"
AGES = [0, 1, *range(5, 91, 5)]


def membership(ds, frame):
    """Store pixel indices per polygon, preserving any overlaps in the boundaries."""
    cells, ids = [], []
    for i, geom in enumerate(frame.geometry):
        window = geometry_window(ds, [geom])
        mask = geometry_mask([geom], (int(window.height), int(window.width)),
                             ds.window_transform(window), invert=True)
        y, x = np.nonzero(mask)
        cells.append((y + int(window.row_off)) * ds.width + x + int(window.col_off))
        ids.append(np.full(len(y), i, dtype=int))
    return np.concatenate(cells), np.concatenate(ids)


def build(source, out):
    out.mkdir(parents=True, exist_ok=True)
    frame = districts().sort_values("district_id").reset_index(drop=True)
    names = frame.drop(columns="geometry")
    paths, inventory, groups = [], [], []
    valid = None
    max_difference = 0.0
    for age in AGES:
        columns = {}
        for sex, label in [("f", "female"), ("m", "male"), ("t", "both_sexes")]:
            path = source / f"ind_{sex}_{age:02d}_2025_CN_1km_R2025A_UA_v1.tif"
            with rasterio.open(path) as ds:
                if ds.shape != (3451, 3504) or ds.crs.to_epsg() != 4326 or ds.count != 1:
                    raise ValueError(path.name)
                if not paths:
                    transform = ds.transform
                    cells, ids = membership(ds, frame)
                if ds.transform != transform:
                    raise ValueError("Misaligned grids")
                data = ds.read(1, masked=True).ravel()
                keep = ~np.ma.getmaskarray(data)
                if valid is None:
                    valid = keep
                    pixel = cells[valid[cells]]
                    district = ids[valid[cells]]
                if not np.array_equal(keep, valid):
                    raise ValueError(f"Different NoData mask in {path}")
                values = data.data[pixel].astype("float64")
                if not np.isfinite(values).all() or values.min() < 0:
                    raise ValueError(f"Invalid counts in {path}")
                columns[label] = values
            paths.append(path)
            inventory.append(dict(age_min=age, sex=label, filename=path.name, url=BASE + path.name,
                                  size_bytes=path.stat().st_size, sha256=digest(path)))
        difference = np.abs(columns["female"] + columns["male"] - columns["both_sexes"])
        max_difference = max(max_difference, float(difference.max()))
        if max_difference > 0.03:
            raise ValueError("Review the independently published combined grids")
        end = {0: 0, 1: 4, 90: None}.get(age, age + 4)
        group = names.assign(year=2025, age_min=age, age_max=end)
        for label, values in columns.items():
            group[label] = np.bincount(district, weights=values, minlength=len(frame))
        groups.append(group)
    detailed = pd.concat(groups, ignore_index=True).sort_values(["district_id", "age_min"])
    detailed["age_max"] = detailed.age_max.astype("Int64")
    summary = names.assign(year=2025, grid_cells=np.bincount(ids, minlength=len(frame)),
                           valid_cells=np.bincount(district, minlength=len(frame)))
    if len(detailed) != 12800 or not summary.valid_cells.gt(0).all():
        raise ValueError("Unexpected district coverage")
    for label in columns:
        summary[label] = detailed.groupby("district_id")[label].sum().to_numpy()
    for label, low, high in [("age_0_4", 0, 4), ("age_5_14", 5, 14), ("age_15_64", 15, 64),
                             ("age_65_plus", 65, 90)]:
        subset = detailed[detailed.age_min.between(low, high)]
        summary[label] = subset.groupby("district_id").both_sexes.sum().to_numpy()
    np.testing.assert_allclose(summary.filter(regex="^age_").sum(axis=1), summary.both_sexes)
    np.testing.assert_allclose(summary.female + summary.male, summary.both_sexes, rtol=1e-5, atol=0.01)
    table(out / "district-population-2025.csv", summary.round(3))
    table(out / "district-age-sex-2025.csv", detailed.round(3))
    table(out / "worldpop-grids.csv", pd.DataFrame(inventory))
    gis(out / "district-population-2025.gpkg", frame.merge(summary.round(3), validate="one_to_one"))
    multiplicity = np.bincount(pixel, minlength=len(valid))
    manifest(out, paths, dict(districts=len(summary), rows=len(detailed), grids=len(paths),
             max_cell_difference=max_difference, valid_grid_cells=int(valid.sum()), outside_districts=int((valid & (multiplicity == 0)).sum()),
             multiple_districts=int((multiplicity > 1).sum()), fewest_cells=int(summary.valid_cells.min())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
