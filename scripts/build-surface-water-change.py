"""Clip JRC v1.5 water occurrence and transitions to India and calculate district areas."""
import argparse
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

from india_grid import IndiaGrid, TILES, area_by_code
from india_release import digest, gis, manifest, table

BASE = "https://s3.waw4-1.cloudferro.com/swift/v1/global-surface-water/download2024/Aggregated/VER1-5/"
CLASSES = ["non_water", "permanent", "new_permanent", "lost_permanent", "seasonal",
           "new_seasonal", "lost_seasonal", "seasonal_to_permanent", "permanent_to_seasonal",
           "ephemeral_permanent", "ephemeral_seasonal"]


def build(source, out):
    out.mkdir(parents=True, exist_ok=True)
    india = IndiaGrid()
    trans = np.zeros((640, len(CLASSES)))
    occ = np.zeros((640, 101))
    inputs, index = [], []
    with zipfile.ZipFile(out / "india-water-1984-2024.zip", "w", allowZip64=True) as z:
        for x, y in TILES:
            paths = []
            tile = f"{x}E_{y}N"
            for layer in ["occurrence", "transitions"]:
                name = f"{layer}_{tile}_v1_5_2024.tif"
                paths.append(source / name)
                index.append(dict(tile=tile, layer=layer, url=f"{BASE}{layer}/{name}",
                                  sha256=digest(paths[-1])))
            inputs.extend(paths)
            with tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp) / f"water_{tile}.tif"
                for ids, area, (freq, change) in india.blocks(x, y, paths, target):
                    if ((freq > 100) & (freq != 255)).any() or ((change > 10) & (change != 255)).any():
                        raise ValueError(tile)
                    occ += area_by_code(ids, area, freq, 101, freq != 255)
                    trans += area_by_code(ids, area, change, 11, change != 255)
                with rasterio.open(target) as ds:
                    if ds.descriptions != ("occurrence", "transitions") or ds.nodata != 255:
                        raise ValueError(target)
                z.write(target, target.name)
            print(tile, flush=True)
    frame = india.result()
    for code, label in enumerate(CLASSES):
        frame[label + "_km2"] = trans[:, code].round(6)
    frame["transition_valid_km2"] = trans.sum(axis=1).round(6)
    frame["occurrence_valid_km2"] = occ.sum(axis=1).round(6)
    frame["occurrence_90_100_km2"] = occ[:, 90:].sum(axis=1).round(6)
    if (trans.sum(axis=1) <= 0).any() or (occ.sum(axis=1) <= 0).any():
        raise ValueError("Review districts without valid samples")
    detail = pd.DataFrame(dict(district_id=np.repeat(frame.district_id.to_numpy(), 101),
                               occurrence_pct=np.tile(np.arange(101), 640), area_km2=occ.ravel().round(6)))
    table(out / "district-occurrence.csv", detail)
    table(out / "district-water.csv", frame.drop(columns="geometry"))
    gis(out / "district-water.gpkg", frame)
    table(out / "source-tiles.csv", pd.DataFrame(index))
    manifest(out, inputs, dict(districts=len(frame), tiles=len(TILES), source_grids=len(inputs),
             classes=len(CLASSES), occurrence_rows=len(detail)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
