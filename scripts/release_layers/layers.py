"""Shared I/O and boundary checks for the district and village releases."""
import argparse
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import shapely as geom


def inputs(dataset):
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    meta = root / "data" / dataset / "metadata.json"
    for item in json.loads(meta.read_text(encoding="utf8"))["source_files"]:
        path = args.source / item["filename"]
        if path.name == "india-soi.geojson":
            path = root / "data/administrative/country" / path.name
            # Compare the Git blob even on Windows checkouts with CRLF.
            digest = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        else:
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != item["sha256"]:
            raise ValueError(f"Unexpected source version for {path.name}")
    args.output.mkdir(exist_ok=True, parents=True)
    return args.source, args.output


def read_layer(path, fields):
    # These releases encode WGS84 longitudes and latitudes as WKB.
    table = pq.read_table(path, columns=[*fields, "geometry"]).to_pandas()
    shapes = geom.from_wkb(table.pop("geometry").to_numpy())
    return gpd.GeoDataFrame(table, geometry=shapes, crs=4326)


def polygons(frame):
    """Keep polygonal parts only and flag any substantial change in area."""
    frame = frame.copy()
    frame["repaired"] = ~frame.is_valid
    bad = frame.loc[frame.repaired]
    if len(bad):
        before = bad.to_crs(6933).area
        fixed = bad.geometry.make_valid()
        for i in fixed.index[fixed.geom_type == "GeometryCollection"]:
            parts = geom.get_parts(geom.get_parts(fixed.at[i]))
            fixed.at[i] = geom.union_all(parts[geom.get_type_id(parts) == 3])
        frame.loc[bad.index, "geometry"] = fixed
        after = fixed.to_crs(6933).area
        frame.loc[bad.index, "area_ok"] = (after - before).abs() <= before * 0.01
    valid = (frame.is_valid & ~frame.is_empty & frame.geom_type.isin(["Polygon", "MultiPolygon"]))
    if "area_ok" in frame:
        valid &= ~frame.pop("area_ok").eq(False)
    print("Geometry repairs", len(bad), "withheld", (~valid).sum(), flush=True)
    return frame.loc[valid].copy()


def districts(source):
    frame = read_layer(source / "LGD_Districts.parquet", ["state_lgd", "dist_lgd", "dtname", "stname"])
    frame = polygons(frame.loc[(frame.state_lgd > 0) & (frame.dist_lgd > 0)])
    frame["key"] = frame.state_lgd * 10000 + frame.dist_lgd
    assert frame.key.is_unique and len(frame) == 783
    return frame.reset_index(drop=True)


def country():
    path = Path(__file__).resolve().parents[2] / "data/administrative/country/india-soi.geojson"
    boundary = gpd.read_file(path).to_crs(4326).geometry.union_all()
    geom.prepare(boundary)
    return boundary


def locate(points, areas):
    """Use only unambiguous interior matches. Zero is an internal sentinel."""
    i, j = geom.STRtree(points).query(areas.geometry.to_numpy(), predicate="contains")
    keys = np.zeros(len(points), dtype=np.int64)
    keys[j] = areas.key.to_numpy()[i]
    keys[np.bincount(j, minlength=len(points)) != 1] = 0
    return keys


def csv(out, stem, table):
    table.to_csv(out / f"cleaned-{stem}.csv", index=False, lineterminator="\n")


def export(out, stem, frame):
    assert frame.crs.to_epsg() == 4326 and len(frame)
    assert frame.is_valid.all() and not frame.is_empty.any()
    name = "cleaned-" + stem
    frame.to_parquet(out / (name + ".parquet"), index=False, compression="zstd", schema_version="1.0.0")
    with tempfile.TemporaryDirectory() as folder:
        gpkg = Path(folder) / (name + ".gpkg")
        frame.to_file(gpkg, driver="GPKG", engine="pyogrio", layer=stem.replace("-", "_"),
                      index=False, promote_to_multi=bool(frame.geom_type.str.contains("Polygon").any()))
        with zipfile.ZipFile(out / (gpkg.name + ".zip"), "w", zipfile.ZIP_DEFLATED, compresslevel=4) as z:
            z.write(gpkg, gpkg.name)
    print(name, len(frame), flush=True)
