"""Build separate, row-preserving rural GeoParquets from pinned local files."""

import argparse
from collections import Counter
import csv
from fractions import Fraction
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import shapely as sh

from admin_polygon_edges import verify_edges
from clean_admin_polygons import digest, POLYGONS
from verify_admin_polygons import area, require


REGISTER = Path(__file__).resolve().parents[1] / "data/administrative/rural-checks"
BATCH = 8192


def decimal_pair(point):
    return tuple(Fraction(str(x)) for x in point)


def remove_roundoff(original, candidate):
    """Only substitute a unique existing vertex. Never round the layer."""
    src = set(map(tuple, sh.get_coordinates(original)))
    coords = sh.get_coordinates(candidate)
    for i, p in enumerate(map(tuple, coords)):
        if p in src:
            continue
        matches = [q for q in src if max(abs(x - y) for x, y in zip(p, q)) < 1e-12]
        if len(matches) == 1:
            coords[i] = matches[0]
    return sh.remove_repeated_points(sh.set_coordinates(candidate, coords))


def polygons(g):
    if g.geom_type in POLYGONS:
        return g
    if g.geom_type == "GeometryCollection":
        parts = [p for p in g.geoms if p.geom_type in POLYGONS]
        if len(parts) == 1:
            return parts[0]
        if parts:
            return sh.union_all(parts)
    return None


def decide(g):
    """Only accept a polygon supported by the source edges and a second method."""
    require(g is not None and not g.is_empty and g.geom_type in POLYGONS, "Unexpected input")
    if g.is_valid:
        return g, "unchanged"
    candidate = polygons(sh.make_valid(g, method="linework"))
    other = sh.make_valid(g, method="structure", keep_collapsed=False)
    if candidate is None or candidate.is_empty:
        return None, "withheld_collapsed" if other.is_empty else "withheld_disagreement"
    if not candidate.is_valid or other.is_empty or not other.is_valid:
        return None, "withheld_disagreement"
    try:
        verify_edges(g, candidate)
        status = "repaired"
    except ValueError:
        candidate = remove_roundoff(g, candidate)
        if candidate.is_empty or not candidate.is_valid:
            return None, "withheld_boundary"
        try:
            verify_edges(g, candidate, convert=decimal_pair, include_source_vertices=True)
            status = "repaired_decimal"
        except ValueError:
            return None, "withheld_boundary"
    # Both a relative and an absolute gate on numerical overlay differences.
    if not candidate.equals(other):
        difference = candidate.symmetric_difference(other).area
        if difference > min(1e-14, candidate.area * 1e-10):
            return None, "withheld_disagreement"
    # Flag substantial ring-area changes for review even when methods agree.
    result = area(candidate)
    if result <= 0 or abs(result - area(g)) > max(10000, result * 0.01):
        return None, "withheld_area"
    return candidate, status


def registry():
    with (REGISTER / "layers.csv").open(encoding="utf-8", newline="") as stream:
        return {r["file"]: r for r in csv.DictReader(stream)}


def export(source, dest, spec):
    require(digest(source) == spec["raw_sha256"], "Unexpected source hash")
    pf = pq.ParquetFile(source)
    src = pf.schema_arrow
    require(src.names[-1] == "geometry" and src.field("geometry").nullable, "Wrong schema")
    geo = json.loads(src.metadata[b"geo"])["columns"]["geometry"]
    allowed = set(geo["geometry_types"])
    require(allowed <= POLYGONS and geo["encoding"] == "WKB", "Unexpected geometry type")
    schema = src.insert(len(src) - 1, pa.field("source_row", pa.int64()))
    schema = schema.insert(len(schema) - 1, pa.field("geometry_status", pa.string()))
    if source.name == "SOI_villages.parquet":
        # The source lists only planar types even though 18,699 records store Z.
        meta = json.loads(src.metadata[b"geo"])
        meta["columns"]["geometry"]["geometry_types"] += ["Polygon Z", "MultiPolygon Z"]
        schema = schema.with_metadata({**src.metadata, b"geo": json.dumps(meta).encode()})
    counts = Counter()
    first = 1
    with pq.ParquetWriter(dest, schema, compression="zstd", compression_level=6) as writer:
        for batch in pf.iter_batches(batch_size=BATCH):
            blobs = batch.column(-1).to_pylist()
            shapes = sh.from_wkb(blobs)
            status = ["unchanged"] * len(blobs)
            for i in np.flatnonzero(~sh.is_valid(shapes)):
                obj, status[i] = decide(shapes[i])
                if obj is None:
                    blobs[i] = None
                else:
                    if obj.geom_type == "Polygon" and allowed == {"MultiPolygon"}:
                        obj = sh.MultiPolygon([obj])
                    require(obj.geom_type in allowed, "Unexpected polygon type")
                    blobs[i] = sh.to_wkb(obj, flavor="iso")
            columns = [*batch.columns[:-1], pa.array(range(first, first + len(blobs)), pa.int64()),
                       pa.array(status), pa.array(blobs, pa.binary())]
            writer.write_batch(pa.RecordBatch.from_arrays(columns, schema=schema))
            counts.update(status)
            first += len(blobs)
    require(first - 1 == int(spec["rows"]), "Input row count mismatch")
    require(first - 1 - counts["unchanged"] == int(spec["invalid"]), "Validity count mismatch")
    return counts


def build(source, output, spec):
    target = output / ("cleaned-" + source.name)
    if target.exists():
        raise FileExistsError(target)
    with TemporaryDirectory(dir=output) as work:
        temp = Path(work) / target.name
        counts = export(source, temp, spec)
        require(digest(temp) == spec["cleaned_sha256"], "Unexpected build hash")
        target.hardlink_to(temp)
        print(source.name, dict(counts), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("sources", nargs="+", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    specs = registry()
    for source in args.sources:
        build(source, args.output, specs[source.name])
