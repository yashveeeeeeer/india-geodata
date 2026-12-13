"""Measure GHS-BUILT-S surface for five epochs on fixed Census districts."""
import argparse
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from rasterio.io import MemoryFile
from rasterio.features import geometry_mask, geometry_window

from india_release import digest, districts, gis, manifest, outline, table

BASE = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_S_GLOBE_R2023A/"
EPOCHS = (1975, 1990, 2000, 2010, 2020)
TILES = [(5, 25), (5, 26), (6, 25), (6, 26), (6, 27), (6, 28), (7, 25), (7, 26),
         (7, 27), (8, 26), (8, 28), (9, 26), (9, 28)]


def build(source, out):
    out.mkdir(parents=True, exist_ok=True)
    frame = districts().sort_values("district_id").reset_index(drop=True)
    shapes = frame.geometry.intersection(outline()).to_crs("ESRI:54009").to_numpy()
    tree = shapely.STRtree(shapes)
    inputs, index, tables = [], [], []
    for year in EPOCHS:
        stem = f"GHS_BUILT_S_E{year}_GLOBE_R2023A_54009_100"
        built = np.zeros(len(frame), dtype="int64")
        cells, valid = np.zeros_like(built), np.zeros_like(built)
        for row, col in TILES:
            tile = f"R{row}_C{col}"
            path = source / f"{stem}_V1_0_{tile}.zip"
            inputs.append(path)
            index.append(dict(year=year, tile=tile, url=f"{BASE}{stem}/V1-0/tiles/{path.name}",
                              sha256=digest(path)))
            with zipfile.ZipFile(path) as archive:
                tif, = [name for name in archive.namelist() if name.endswith(".tif")]
                if Path(tif).stem != path.stem:
                    raise ValueError("Grid and archive names disagree")
                raw = archive.read(tif)
            with MemoryFile(raw) as mem, mem.open() as grid:
                # Coastal tiles can be cropped to a subset of the nominal tile.
                left = -18041000 + (col - 1) * 1000000
                top = 9000000 - (row - 1) * 1000000
                b = grid.bounds
                if (grid.crs.to_authority() != ("ESRI", "54009") or grid.count != 1
                        or grid.nodata != 65535 or grid.res != (100, 100)
                        or b.left < left or b.right > left + 1000000
                        or b.top > top or b.bottom < top - 1000000
                        or (b.left - left) % 100 or (top - b.top) % 100):
                    raise ValueError(path.name)
                data = grid.read(1)
                tile_box = shapely.box(left, top - 1000000, left + 1000000, top)
                for i in tree.query(tile_box, predicate="intersects"):
                    geom = shapes[i].intersection(tile_box)
                    if geom.area == 0:
                        continue
                    win = geometry_window(grid, [geom], boundless=True)
                    shape = (int(win.height), int(win.width))
                    mask = geometry_mask([geom], shape, grid.window_transform(win), invert=True)
                    cells[i] += int(mask.sum())
                    r, c = int(win.row_off), int(win.col_off)
                    a, btm = max(0, r), min(data.shape[0], r + shape[0])
                    lo, hi = max(0, c), min(data.shape[1], c + shape[1])
                    if a >= btm or lo >= hi:
                        continue
                    values = data[a:btm, lo:hi][mask[a-r:btm-r, lo-c:hi-c]]
                    values = values[values != grid.nodata]
                    if values.max(initial=0) > 10000:
                        raise ValueError("Area exceeds cell size")
                    valid[i] += values.size
                    built[i] += values.sum(dtype="int64")
            del data, raw
        if not (valid <= cells).all() or not (built <= valid * 10000).all():
            raise ValueError("Review grid coverage")
        areas = pd.array(built, dtype="Int64")
        areas[valid == 0] = pd.NA
        tables.append(frame[["district_id", "district_2011", "state_2011"]].assign(
            year=year, grid_cells=cells, valid_cells=valid, built_m2=areas, built_km2=areas / 1e6))
        frame[f"built_{year}_km2"] = areas / 1e6
        frame[f"valid_{year}"] = valid
        print(year, flush=True)
    detail = pd.concat(tables).sort_values(["district_id", "year"])
    if detail.groupby("district_id").grid_cells.nunique().max() != 1:
        raise ValueError("Grid alignment changed between epochs")
    frame["grid_cells"] = cells
    table(out / "district-built-up.csv", detail)
    gis(out / "district-built-up.gpkg", frame)
    table(out / "source-tiles.csv", pd.DataFrame(index))
    manifest(out, inputs, dict(districts=len(frame), years=list(EPOCHS), tiles=len(inputs),
             rows=len(detail), no_samples=int(detail.built_m2.isna().sum()),
             incomplete=int((detail.valid_cells < detail.grid_cells).sum())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
