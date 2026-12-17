"""Create polygon-only copies of the listed administrative GeoParquets."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import tempfile

import pyarrow as pa
import pyarrow.parquet as pq
import shapely as sh

from admin_polygon_edges import verify_edges


REGISTRY = Path(__file__).resolve().parents[1] / "data/administrative/geometry-checks"
POLYGONS = {"Polygon", "MultiPolygon"}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def registry():
    with (REGISTRY / "layers.csv").open(encoding="utf-8", newline="") as stream:
        return {row["file"]: row for row in csv.DictReader(stream)}


def repair(shape):
    if shape is None or shape.is_empty or shape.geom_type not in POLYGONS:
        raise ValueError("Expected a nonempty polygon")
    if shape.is_valid:
        return shape
    candidate = sh.make_valid(shape, method="linework")
    if candidate.geom_type == "GeometryCollection":
        parts = [p for p in candidate.geoms if p.geom_type in POLYGONS]
        candidate = parts[0] if len(parts) == 1 else sh.union_all(parts)
    if candidate.geom_type not in POLYGONS or not candidate.is_valid or candidate.is_empty:
        raise ValueError("No valid polygonal result")
    # Validity alone is insufficient. Independently check odd edge multiplicity
    # and verify every new vertex against an actual source intersection.
    verify_edges(shape, candidate)
    return candidate


def transform(source, expected):
    if digest(source) != expected["raw_sha256"]:
        raise ValueError(f"Unrecognized source bytes for {source.name}")
    data = pq.read_table(source)
    if len(data) != int(expected["rows"]):
        raise ValueError("Unexpected source row count")
    blobs = data["geometry"].to_pylist()
    geo = json.loads(data.schema.metadata[b"geo"])["columns"]["geometry"]
    allowed = set(geo["geometry_types"])
    changed = 0
    for i, blob in enumerate(blobs):
        shape = sh.from_wkb(blob)
        result = repair(shape)
        if result is shape:
            continue
        if result.geom_type == "Polygon" and allowed == {"MultiPolygon"}:
            result = sh.MultiPolygon([result])
        if result.geom_type not in allowed:
            raise ValueError("Geometry type outside the source schema")
        blobs[i] = result.wkb
        changed += 1
    if changed != int(expected["repaired"]):
        raise ValueError(f"Unexpected number of repairs in {source.name}")
    if list(sh.total_bounds(sh.from_wkb(blobs))) != geo["bbox"]:
        raise ValueError("Layer extent changed")
    field = data.schema.field("geometry")
    result = data.set_column(data.schema.get_field_index("geometry"), field,
                             pa.array(blobs, type=field.type))
    result.validate(full=True)
    return result


def build(source, output, expected):
    target = output / ("cleaned-" + source.name)
    if target.exists():
        raise FileExistsError(target)
    data = transform(source, expected)
    with tempfile.TemporaryDirectory(dir=output) as folder:
        temp = Path(folder) / target.name
        pq.write_table(data, temp, compression="zstd", compression_level=9)
        if digest(temp) != expected["cleaned_sha256"]:
            raise ValueError("Output hash changed. Check the build versions.")
        # Link only after verification. An existing destination cannot be replaced.
        target.hardlink_to(temp)
    print(f"{target.name}  {len(data)} rows, {expected['repaired']} geometries repaired")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("sources", type=Path, nargs="+")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    layers = registry()
    for path in args.sources:
        build(path, args.output, layers[path.name])
