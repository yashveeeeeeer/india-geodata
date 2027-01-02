"""Read large polygon inventories without holding a whole map in memory."""
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import shapely as sh

from layers import country, csv, polygons


def text(series):
    return series.astype("string").str.strip().replace(
        ["", "-", "NULL", "null", "N/A", "None", "<Null>"], pd.NA)


def batches(paths, columns):
    for path in paths:
        table = pq.ParquetFile(path)
        geo = json.loads(table.metadata.metadata[b"geo"])["columns"]["geometry"]
        assert geo["encoding"] == "WKB"
        if "crs" in geo:
            from pyproj import CRS
            assert CRS(geo["crs"]).equals(CRS(4326), ignore_axis_order=True)
        fields = [k for k in table.schema_arrow.names if k in columns or k == "geometry"]
        offset = 0
        for batch in table.iter_batches(25000, columns=fields):
            rows = batch.to_pandas()
            rows.index += offset
            offset += len(rows)
            yield path.name, rows
        assert table.metadata.num_rows == offset


def screen(raw, frame, status, outline, lines):
    frame.insert(0, "source_row", raw.index + 1)
    shape = sh.from_wkb(raw.geometry.to_numpy())
    extent = sh.bounds(shape)
    ok = (np.isfinite(extent).all(axis=1) & (extent[:, 0] >= -180) &
          (extent[:, 1] >= -90) & (extent[:, 2] <= 180) & (extent[:, 3] <= 90))
    status.loc[status.isna() & ~ok] = "invalid_coordinates"
    selected = gpd.GeoDataFrame(frame, geometry=shape, crs=4326).loc[status.isna()].copy()
    status.loc[selected.index] = "unresolved_geometry"
    if lines:
        selected = selected.loc[selected.geom_type.isin(["LineString", "MultiLineString"]) &
                                selected.is_valid & ~selected.is_empty].copy()
        selected["repaired"] = False
    else:
        selected = polygons(selected)
    status.loc[selected.index] = "outside_outline"
    selected = selected.loc[sh.intersects(outline, selected.geometry.to_numpy())].copy()
    selected["crosses_outline"] = ~sh.covers(outline, selected.geometry.to_numpy())
    status.loc[selected.index] = "mapped"
    return selected


def covered_keys(frame, period, classes):
    # Ignore ring starts, part order and single versus multipart wrappers.
    parts = frame.geometry.normalize().to_numpy()
    one = sh.get_num_geometries(parts) == 1
    parts[one] = sh.get_geometry(parts[one], 0)
    keys = np.array([hashlib.blake2b(b, digest_size=16).digest()
                     for b in sh.to_wkb(parts)], dtype="V16").view("uint64").reshape(-1, 2)
    if period:
        keys[:, 1] ^= pd.util.hash_pandas_object(frame[period], index=False).to_numpy()
    labels = pd.util.hash_pandas_object(frame[classes], index=False).to_numpy()
    return np.column_stack([keys, labels])


def classify(parts, folder):
    # Compare across file and batch boundaries. Partition by the first hash
    # byte to bound the memory used by each group of duplicate checks.
    flags = np.zeros(sum(parts), dtype="uint8")
    for path in folder.glob("keys-*.bin"):
        data = np.fromfile(path, dtype="uint64").reshape(-1, 4)
        block = pd.DataFrame(data, columns=["a", "b", "label", "row"])
        same = block.duplicated(["a", "b"], keep=False)
        copies = block.loc[same]
        different = copies.groupby(["a", "b"]).label.transform("nunique") > 1
        flags[copies.loc[copies.duplicated(["a", "b"]), "row"].to_numpy()] = 1
        flags[copies.loc[different, "row"].to_numpy()] = 2
    return flags


def write_part(out, stem, folder, paths, lines):
    name = "cleaned-" + stem
    package = folder / (name + ".gpkg")
    writer = None
    count = 0
    try:
        for path in paths:
            frame = gpd.read_parquet(path)
            if not len(frame):
                continue
            assert frame.crs.to_epsg() == 4326 and frame.is_valid.all() and not frame.is_empty.any()
            frame.to_file(package, driver="GPKG", layer=stem.replace("-", "_"),
                          index=False, engine="pyogrio", promote_to_multi=True,
                          geometry_type="MultiLineString" if lines else "MultiPolygon", append=count > 0)
            rows = pa.Table.from_pandas(frame.drop(columns="geometry"), preserve_index=False)
            rows = rows.append_column("geometry", pa.array(frame.geometry.to_wkb(), type=pa.binary()))
            if writer is None:
                geo = {"version": "1.0.0", "primary_column": "geometry",
                       "columns": {"geometry": {"encoding": "WKB", "geometry_types": []}}}
                schema = rows.schema.with_metadata({b"geo": json.dumps(geo).encode()})
                writer = pq.ParquetWriter(out / (name + ".parquet"), schema, compression="zstd")
            writer.write_table(rows)
            count += len(frame)
    finally:
        if writer:
            writer.close()
    assert count
    with zipfile.ZipFile(out / (name + ".gpkg.zip"), "w", zipfile.ZIP_DEFLATED, compresslevel=4) as z:
        z.write(package, package.name)
    package.unlink()
    print(name, count, flush=True)


def inventory(paths, out, stem, columns, fields, classes, period=None, lines=False):
    outline = country()
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        sizes = []
        total = 0
        for j, (name, raw) in enumerate(batches(paths, columns)):
            frame, status = fields(name, raw)
            clean = screen(raw, frame, status, outline, lines)
            clean.insert(0, "source_file", name)
            clean.to_parquet(folder / f"map-{j}.parquet", index=False, compression="zstd")
            audit = pd.DataFrame({"source_file": name, "source_row": raw.index + 1, "status": status})
            audit.to_parquet(folder / f"rows-{j}.parquet", index=False)
            keys = covered_keys(clean, period, classes)
            rows = np.arange(total, total + len(clean), dtype="uint64")
            groups = keys[:, 0] % 64
            for group in np.unique(groups):
                mask = groups == group
                with (folder / f"keys-{group}.bin").open("ab") as f:
                    np.column_stack([keys[mask], rows[mask]]).tofile(f)
            total += len(clean)
            sizes.append(len(clean))
        flags = classify(sizes, folder)
        offset = size = 0
        part = 1
        pending = []
        results = []
        for j, n in enumerate(sizes):
            path = folder / f"map-{j}.parquet"
            table = gpd.read_parquet(path)
            records = pd.read_parquet(folder / f"rows-{j}.parquet")
            tags = flags[offset:offset + n]
            offset += n
            records.loc[records.status.eq("mapped"), "status"] = np.take(
                ["mapped", "duplicate", "conflicting_labels"], tags)
            table = table.loc[tags == 0]
            summary = records.groupby(["source_file", "status"]).size().rename("records").reset_index()
            summary["repaired"] = np.where(summary.status == "mapped", table.repaired.sum(), 0)
            summary["crosses_outline"] = np.where(summary.status == "mapped", table.crosses_outline.sum(), 0)
            results.append(summary)
            if len(table):
                if tags.any():
                    table.to_parquet(path, index=False, compression="zstd")
                size += pq.read_metadata(path).row_group(0).total_byte_size
                pending.append(path)
            if pending and (size >= 1100000000 or j == len(sizes) - 1):
                write_part(out, f"{stem}-{part:02}", folder, pending, lines)
                for saved in pending:
                    saved.unlink()
                pending = []
                size = 0
                part += 1
        assert offset == total and part > 1
        index = pd.concat(results).groupby(["source_file", "status"], as_index=False).sum()
        print(index.groupby("status").sum(numeric_only=True))
        csv(out, stem + "-index", index)
