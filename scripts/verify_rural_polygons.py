"""Check every DuckDB output row against the original PyArrow record."""

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

import duckdb
import numpy as np
import pyarrow.parquet as pq
import shapely as sh

from admin_polygon_edges import verify_edges
from clean_admin_polygons import digest
from rural_polygons import BATCH, decimal_pair, registry
from verify_admin_polygons import area, require


def check_change(before, after, status):
    require(not before.is_valid and not before.is_empty, "Changed a valid or missing shape")
    if after is None:
        require(status in {"withheld_disagreement", "withheld_collapsed",
                           "withheld_boundary", "withheld_area"}, "Unexplained null")
        if status == "withheld_collapsed":
            require(sh.make_valid(before, method="structure", keep_collapsed=False).is_empty,
                    "Polygon survives a claimed collapse")
        return "", ""
    require(status in {"repaired", "repaired_decimal"}, "Unexpected change")
    options = {} if status == "repaired" else dict(convert=decimal_pair, include_source_vertices=True)
    crossings = verify_edges(before, after, **options)
    alternate = sh.make_valid(before, method="structure", keep_collapsed=False)
    require(alternate.is_valid and not alternate.is_empty, "No supporting polygon")
    if not alternate.equals(after):
        difference = alternate.symmetric_difference(after).area
        require(difference <= 1e-14 and difference <= after.area * 1e-10, "Conflicting faces")
    measured = area(after)
    delta = measured - area(before)
    require(measured > 0 and abs(delta) <= max(10000, measured * 0.01), "Check area change")
    return crossings, f"{delta:.9f}"


def verify(source, target, spec, inspect_batch=None):
    require(digest(source) == spec["raw_sha256"], "Source hash mismatch")
    require(digest(target) == spec["cleaned_sha256"], "Output hash mismatch")
    pf = pq.ParquetFile(source)
    original = pf.schema_arrow
    actual = pq.ParquetFile(target).schema_arrow
    attrs = original.names[:-1]
    require(actual.names == attrs + ["source_row", "geometry_status", "geometry"], "Field order")
    for field in original:
        require(actual.field(field.name).equals(field, check_metadata=True), "Field changed")
    metadata = original.metadata.copy()
    if source.name == "SOI_villages.parquet":
        expected = json.loads(metadata[b"geo"])
        expected["columns"]["geometry"]["geometry_types"] += ["Polygon Z", "MultiPolygon Z"]
        metadata[b"geo"] = json.dumps(expected).encode()
    require(metadata == actual.metadata, "Metadata changed")
    z_count = 0
    geo = json.loads(actual.metadata[b"geo"])["columns"]["geometry"]
    lo, hi = np.full(2, np.inf), np.full(2, -np.inf)
    changes, counts = [], Counter()
    offset = 0
    with duckdb.connect(config={"threads": 1, "memory_limit": "1200MB"}) as db:
        query = db.sql("SELECT * FROM read_parquet(?)", params=[str(target)])
        require(str(query.types[-1]) == "GEOMETRY('OGC:CRS84')", "Unexpected coordinate system")
        reader = query.to_arrow_reader(batch_size=BATCH)
        for raw, out in zip(pf.iter_batches(batch_size=BATCH), reader, strict=True):
            rows = raw.num_rows
            require(rows == out.num_rows, "Batch length mismatch")
            for name in attrs:
                require(raw.column(name).equals(out.column(name)), f"Field mismatch in {name}")
            ordinal = out.column("source_row").to_numpy()
            require(np.array_equal(ordinal, np.arange(offset + 1, offset + rows + 1)), "Row order")
            status = np.array(out.column("geometry_status").to_pylist(), dtype=object)
            counts.update(status)
            left = raw.column("geometry").to_numpy(zero_copy_only=False)
            right = out.column("geometry").to_numpy(zero_copy_only=False)
            changed = np.flatnonzero(status != "unchanged")
            require(np.array_equal(changed, np.flatnonzero(left != right)), "Undeclared change")
            geoms = sh.from_wkb(right)
            ok = ~sh.is_missing(geoms)
            valid = geoms[ok]
            require(sh.is_valid(valid).all() and (sh.area(valid) > 0).all(), "Invalid output")
            types = {"Polygon": 3, "MultiPolygon": 6}
            require(set(sh.get_type_id(valid)) <= {types[k.split()[0]] for k in geo["geometry_types"]},
                    "Geometry type mismatch")
            z = sh.has_z(geoms)
            if z.any():
                z_count += int(z.sum())
                require(sh.has_z(sh.from_wkb(left[z])).all(), "Introduced Z")
                coords = sh.get_coordinates(geoms[z], include_z=True)
                require((coords[:, 2] == 0).all(), "Unexpected elevation")
                require(all(b == sh.to_wkb(g, flavor="iso") for b, g in zip(right[z], geoms[z])),
                        "Unexpected 3D WKB encoding")
            bbox = sh.bounds(geoms)
            require(np.isfinite(bbox[ok]).all(), "Nonfinite coordinates")
            lo = np.minimum(lo, bbox[ok, :2].min(axis=0))
            hi = np.maximum(hi, bbox[ok, 2:].max(axis=0))
            for i in changed:
                before = sh.from_wkb(left[i])
                crossings, delta = check_change(before, geoms[i], status[i])
                changes.append(dict(
                    file=source.name, source_row=ordinal[i], status=status[i],
                    error=sh.is_valid_reason(before), parts_before=sh.get_num_geometries(before),
                    parts_after=sh.get_num_geometries(geoms[i]), crossings=crossings,
                    area_delta_m2=delta, original_wkb_sha256=hashlib.sha256(left[i]).hexdigest(),
                    cleaned_wkb_sha256=hashlib.sha256(right[i]).hexdigest() if ok[i] else ""))
            if inspect_batch:
                inspect_batch(ordinal, status, geoms, bbox)
            offset += rows
    require(z_count == (18699 if source.name == "SOI_villages.parquet" else 0), "Z count")
    require([*lo, *hi] == geo["bbox"], "Unexpected extent")
    require(offset == int(spec["rows"]) and len(changes) == int(spec["invalid"]), "Counts differ")
    require(counts["repaired"] + counts["repaired_decimal"] == int(spec["repaired"]), "Repairs")
    require(sum(v for k, v in counts.items() if k.startswith("withheld")) == int(spec["withheld"]),
            "Withheld count")
    return changes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cleaned", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("originals", nargs="+", type=Path)
    args = parser.parse_args()
    layers = registry()
    results = []
    for path in args.originals:
        results.extend(verify(path, args.cleaned / ("cleaned-" + path.name), layers[path.name]))
        print("Verified", path.name, flush=True)
    with args.report.open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
