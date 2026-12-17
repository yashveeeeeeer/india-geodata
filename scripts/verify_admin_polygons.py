"""Reconcile a cleaned GeoParquet against its original and the GeoJSONL archive."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import zlib

import duckdb
import numpy as np
import orjson
import pyarrow.parquet as pq
import py7zr
from pyproj import Geod
import shapely as sh

from admin_polygon_edges import verify_edges
from clean_admin_polygons import digest, registry


GEOD = Geod(ellps="WGS84")


def require(test, message):
    if not test:
        raise ValueError(message)


def area(polygon):
    return abs(GEOD.geometry_area_perimeter(sh.orient_polygons(polygon))[0])


def key(values):
    return orjson.dumps(values, option=orjson.OPT_SORT_KEYS)


def check_archive(source, archive, original, cache):
    """Match the multiset of attributes and geometry, preserving repeat records."""
    props = original.drop(["geometry"]).to_pylist()
    by_value = {}
    for i, row in enumerate(props):
        by_value.setdefault(key(row), []).append(i)
    filename = source.stem + ".geojsonl"
    with tempfile.TemporaryDirectory() as folder:
        with py7zr.SevenZipFile(archive) as bundle:
            require(bundle.getnames() == [filename], "Unexpected archive member")
            info, = bundle.list()
            require(info.is_file and not info.is_symlink, "Expected an ordinary file")
            if cache is None:
                bundle.extract(path=folder, targets=[filename])
            member = Path(folder if cache is None else cache) / filename
        require(member.stat().st_size == info.uncompressed, "Incorrect member length")
        checksum = 0
        with member.open("rb") as lines:
            for line in lines:
                checksum = zlib.crc32(line, checksum)
                item = orjson.loads(line)
                attributes = key(item["properties"])
                matches = by_value.get(attributes, [])
                other = sh.from_geojson(orjson.dumps(item["geometry"]))
                i = next((j for j in matches if sh.equals_identical(
                    other, sh.from_wkb(original["geometry"][j].as_py()))), None)
                require(i is not None, "Archive row lacks an exact source match")
                matches.remove(i)
                if not matches:
                    del by_value[attributes]
        require(checksum == info.crc32, "Archive member checksum mismatch")
    require(not by_value, "Archive missing source records")


def verify(source, archive, output, pinned, cache=None):
    for path, field in [(source, "raw_sha256"), (archive, "archive_sha256"),
                        (output, "cleaned_sha256")]:
        require(digest(path) == pinned[field], f"Unexpected bytes in {path.name}")
    original = pq.read_table(source)
    schema = pq.ParquetFile(output).schema_arrow
    require(original.schema.equals(schema, check_metadata=True), "Schema or metadata changed")
    require(len(original) == int(pinned["rows"]), "Source row count mismatch")
    check_archive(source, archive, original, cache)
    return verify_rows(source.name, original, output, int(pinned["repaired"]))


def verify_rows(name, original, output, expected):
    props = original.drop(["geometry"]).to_pylist()
    meta = json.loads(original.schema.metadata[b"geo"])["columns"]["geometry"]
    changes, bounds = [], []
    with duckdb.connect(config={"threads": 1}) as db:
        cursor = db.execute("SELECT * FROM read_parquet(?)", [str(output)])
        require([col[0] for col in cursor.description] == original.schema.names, "Field order changed")
        require(str(cursor.description[-1][1]) == "GEOMETRY('OGC:CRS84')", "Unexpected CRS")
        for i, attrs in enumerate(props):
            row = cursor.fetchone()
            require(row is not None and dict(zip(original.schema.names[:-1], row[:-1], strict=True))
                    == attrs, f"Attribute or order mismatch at row {i + 1}")
            raw = original["geometry"][i].as_py()
            before, after = sh.from_wkb(raw), sh.from_wkb(row[-1])
            require(after.geom_type in meta["geometry_types"] and after.is_valid
                    and not after.is_empty and after.area > 0, f"Invalid output at row {i + 1}")
            bounds.append(after.bounds)
            if before.is_valid:
                require(raw == row[-1], f"Valid WKB changed at row {i + 1}")
                continue
            nodes = verify_edges(before, after)
            changes.append({
                "file": name, "source_row": i + 1,
                "reason": sh.is_valid_reason(before),
                "parts_before": int(sh.get_num_geometries(before)),
                "parts_after": int(sh.get_num_geometries(after)),
                "crossings": nodes,
                "area_delta_m2": f"{area(after) - area(before):.9f}",
                "before_wkb_sha256": hashlib.sha256(raw).hexdigest(),
                "after_wkb_sha256": hashlib.sha256(row[-1]).hexdigest(),
            })
        require(cursor.fetchone() is None, "Unexpected extra records")
    x1, y1, x2, y2 = np.array(bounds).T
    require([x1.min(), y1.min(), x2.max(), y2.max()] == meta["bbox"], "Extent changed")
    require(len(changes) == expected, "Unexpected count of changed geometries")
    return changes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="Folder with original Parquets and 7z archives")
    parser.add_argument("output", type=Path, help="Folder containing the cleaned Parquets")
    parser.add_argument("log", type=Path, help="New change log CSV")
    parser.add_argument("--cache", type=Path, help="Optional folder of extracted GeoJSONL members")
    args = parser.parse_args()
    report = []
    for filename, record in registry().items():
        path = args.original / filename
        report.extend(verify(path, path.with_suffix(".geojsonl.7z"),
                             args.output / ("cleaned-" + filename), record, args.cache))
        print("Verified", filename)
    with args.log.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=report[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(report)
