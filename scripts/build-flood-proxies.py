"""Make single-band, marked-only maps from EOS-RS flood proxy imagery."""
import argparse
import shutil
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.io import MemoryFile

from india_release import digest, manifest, table

EVENTS = [
    ("delhi", "2023-07-12", "0.9", "eos-rs_20230712_fpm_s1_india_newdelhi_floods_v0.9.zip",
     "51846725a4826e3233b564a86798b7d633fd3661b8643d366603fe77e758470e"),
    ("northern-haryana", "2023-07-12", "0.4", "eos-rs_20230712_fpm_s1_india_northernharyana_floods_v0.4.zip",
     "2f0e4093e7576c41cbd5afdaddb54ace35d9da181488cc2860f2b1aa410b2bcf"),
    ("odisha-dana", "2024-10-28", "0.9", "eos-rs_20241028_fpm_s1_india_cyclone_dana_floods_v0.9.zip",
     "3155aaead86e0eb00872bcfd0a20d8f1f1c69f4bb1408694441600fae6c103e6"),
]
BLUE = (100, 200, 255, 255)


def mapped_pixels(ds):
    if ds.count == 1:
        data = ds.read(1)
        if ds.nodata != 0 or ds.colormap(1)[1] != BLUE or not np.array_equal(np.unique(data), [0, 1]):
            raise ValueError("Unexpected palette")
        return data
    if ds.count != 4 or ds.colorinterp[-1].name != "alpha":
        raise ValueError("Unexpected channels")
    alpha = ds.read(4)
    if not np.array_equal(np.unique(alpha), [0, 255]):
        raise ValueError("Unexpected opacity")
    mask = alpha == 255
    for band, value in enumerate(BLUE[:3], 1):
        if not np.array_equal(ds.read(band), mask * value):
            raise ValueError("Unexpected symbol colours")
    return mask.astype("uint8")


def build(source, out):
    out.mkdir(parents=True, exist_ok=True)
    inputs, rows = [], []
    for location, date, version, filename, expected in EVENTS:
        path = source / filename
        if digest(path) != expected:
            raise ValueError(f"Review edition and legend for {path}")
        inputs.append(path)
        with zipfile.ZipFile(path) as z:
            if z.testzip() is not None:
                raise ValueError(filename)
            member, = [n for n in z.namelist() if n.lower().endswith(".tif")]
            data = z.read(member)
        superseded = location == "northern-haryana"
        status = "superseded" if superseded else "preliminary"
        suffix = "-superseded" if superseded else ""
        target = out / f"{location}-{date}{suffix}.tif"
        with MemoryFile(data) as src, src.open() as ds:
            if ds.crs.to_epsg() != 4326:
                raise ValueError(member)
            mask = mapped_pixels(ds)
            with rasterio.open(target, "w", driver="COG", compress="DEFLATE", overview_resampling="nearest",
                               dtype="uint8", count=1, nodata=0, transform=ds.transform, crs=ds.crs,
                               height=ds.height, width=ds.width) as dst:
                dst.write(mask, 1)
                dst.set_band_description(1, "Likely inundation (1). Unmarked areas are NoData.")
                dst.update_tags(source=member, date=date, status=status,
                                credits="EOS-RS, modified Copernicus Sentinel data")
            with rasterio.open(target) as result:
                if (ds.transform != result.transform or result.nodata != 0
                        or result.tags(ns="IMAGE_STRUCTURE").get("LAYOUT") != "COG"
                        or not np.array_equal(result.read(1), mask)):
                    raise ValueError(target)
            rows.append(dict(location=location, date=date, version=version, status=status,
                             raster=target.name,
                             original=filename, original_raster=member, marked_pixels=int(mask.sum()),
                             width=ds.width, height=ds.height, **ds.bounds._asdict()))
        shutil.copyfile(path, out / filename)
    table(out / "flood-map-index.csv", pd.DataFrame(rows))
    manifest(out, inputs, dict(maps=len(rows), marked_pixels={r["location"]: r["marked_pixels"] for r in rows}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
