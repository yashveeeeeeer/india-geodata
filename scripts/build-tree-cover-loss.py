"""Summarise annual Hansen v1.13 tree-cover loss on a fixed 2000 canopy baseline."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from india_grid import IndiaGrid, TILES, area_by_code
from india_release import digest, gis, manifest, table

BASE = "https://storage.googleapis.com/earthenginepartners-hansen/GFC-2025-v1.13/"


def build(source, out):
    out.mkdir(parents=True, exist_ok=True)
    india = IndiaGrid()
    inputs, index = [], []
    baseline = np.zeros((640, 3))
    annual = np.zeros((640, 26))
    for x, y in TILES:
        tile = f"{y:02d}N_{x:03d}E"
        paths = []
        for layer in ["lossyear", "datamask", "treecover2000"]:
            name = f"Hansen_GFC-2025-v1.13_{layer}_{tile}.tif"
            paths.append(source / name)
            index.append(dict(tile=tile, layer=layer, url=BASE + name, sha256=digest(paths[-1])))
        inputs.extend(paths)
        for ids, km2, (year, mask, canopy) in india.blocks(x, y, paths):
            if year.max() > 25 or mask.max() > 2 or canopy.max() > 100:
                raise ValueError(tile)
            land = mask == 1
            trees = land & (canopy >= 30)
            hectares = 100 * km2
            code = ids * 3 + land.astype("uint16") + trees
            weights = np.repeat(hectares, ids.shape[1])
            baseline += np.bincount(code.ravel(), weights=weights, minlength=641*3).reshape(641, 3)[1:]
            annual += area_by_code(ids, hectares, year, 26, trees & (year > 0))
        print(tile, flush=True)
    frame = india.result()
    land_ha = baseline[:, 1:].sum(axis=1)
    tree_ha = baseline[:, 2]
    loss_ha = annual[:, 1:].sum(axis=1)
    missing = land_ha == 0
    if (loss_ha > tree_ha + 1e-5).any() or frame.loc[missing, "district_id"].tolist() != ["587"]:
        raise ValueError("Check land and baseline coverage")
    # No land pixels in the Hansen mask for Lakshadweep. Keep unknowns blank.
    frame["has_land_pixels"] = ~missing
    annual[missing] = np.nan
    tree_ha[missing] = np.nan
    loss_ha[missing] = np.nan
    land_ha[missing] = np.nan
    frame["land_ha"] = land_ha.round(4)
    frame["tree_cover_2000_ha"] = tree_ha.round(4)
    frame["loss_2001_2025_ha"] = loss_ha.round(4)
    frame["loss_pct"] = np.divide(loss_ha * 100, tree_ha, out=np.full(640, np.nan),
                                   where=tree_ha > 0).round(6)
    detail = pd.DataFrame(dict(district_id=np.repeat(frame.district_id.to_numpy(), 25),
                               year=np.tile(np.arange(2001, 2026), 640),
                               loss_ha=annual[:, 1:].ravel().round(4)))
    table(out / "annual-loss.csv", detail)
    table(out / "district-tree-cover.csv", frame.drop(columns="geometry"))
    gis(out / "district-tree-cover.gpkg", frame)
    table(out / "source-tiles.csv", pd.DataFrame(index))
    manifest(out, inputs, dict(districts=len(frame), source_grids=len(inputs), threshold_pct=30,
             annual_rows=len(detail), no_land=frame.loc[missing, "district_id"].tolist(),
             districts_without_baseline=int((tree_ha == 0).sum())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
