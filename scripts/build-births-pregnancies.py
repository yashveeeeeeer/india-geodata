"""Aggregate the two 2015 WorldPop v2 estimate grids by 2011 Census district."""
import argparse
import shutil
import subprocess
from pathlib import Path

import numpy as np
import rasterio
from rasterio.io import MemoryFile
from rasterio.features import geometry_mask, geometry_window

from india_release import digest, districts, gis, manifest, table

GRIDS = [
    ("Births", "births", "936f06bd28d8a03b88e9bfc7940af1af15f61ebef289b2ee95b0a0e4498c5510"),
    ("Pregnancies", "pregs", "5cadf542f59579fd0d712c07351d3271e17e5505e45aa4d6168be2a71358a431"),
]


def member(archive, filename):
    # bsdtar reads 7-Zip containers without unpacking unrelated files.
    return subprocess.check_output([shutil.which("bsdtar") or "tar", "-xOf", str(archive), filename])


def build(source, out):
    frame = districts().sort_values("district_id")
    frame["year"] = 2015
    out.mkdir(parents=True, exist_ok=True)
    inputs = []
    for name, code, expected in GRIDS:
        path = source / f"India_1km_{name}.7z"
        if digest(path) != expected or b"Version 2.0 2015" not in member(path, "README.txt"):
            raise ValueError("Verify year and version against archive notes")
        raw = member(path, f"IND_{code}_pp_v2_2015.tif")
        with MemoryFile(raw) as file, file.open() as ds:
            if ds.crs.to_epsg() != 4326 or ds.count != 1:
                raise ValueError(path.name)
            if inputs and (transform != ds.transform or shape != ds.shape):
                raise ValueError("Misaligned grids")
            transform, shape = ds.transform, ds.shape
            totals, counts = [], []
            values = ds.read(1, masked=True)
            for geom in frame.geometry:
                win = geometry_window(ds, [geom])
                part = values[win.toslices()]
                mask = geometry_mask([geom], part.shape, ds.window_transform(win), invert=True)
                data = part[mask].compressed()
                if not len(data) or not np.isfinite(data).all() or data.min() < 0:
                    raise ValueError("Check grid values and coverage")
                counts.append(len(data))
                totals.append(round(data.sum(dtype="float64"), 3))
            frame[name.lower()] = totals
            frame[name.lower() + "_cells"] = counts
        shutil.copyfile(path, out / path.name)
        inputs.append(path)
    if not frame.pregnancies.ge(frame.births).all():
        raise ValueError("Review district estimates")
    table(out / "district-estimates-2015.csv", frame.drop(columns="geometry"))
    gis(out / "district-estimates-2015.gpkg", frame)
    manifest(out, inputs, dict(districts=len(frame), year=2015, grids=2,
             min_birth_cells=int(frame.births_cells.min()), min_pregnancy_cells=int(frame.pregnancies_cells.min())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
