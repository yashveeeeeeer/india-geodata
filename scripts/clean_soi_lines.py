"""Build separate GeoParquet line layers from four archived Survey of India files."""

import argparse
import hashlib
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from shapely import MultiLineString, from_wkb, get_parts, to_wkb


# Each object ID is scoped to its own layer. The two sets record whole
# features to withhold and multipart features with one collapsed component.
SOURCES = {
    "SOI_Ferries": (
        "06e1263c6e794ecaead1d02e9d7907ea9b02110800df8c8351f759cf526b9ab3",
        {377, 2415, 2529, 3480, 4499, 5112, 8102, 8277}, {458, 8925},
    ),
    "SOI_Steamer_service": (
        "69806557bafc11ac5004b078ee7d8bfcf4b2cd30375b3729549ff5dab2c83e68",
        {51, 57}, set(),
    ),
    "SOI_Metros": (
        "d594f3c24d1dbb7a65c2dfc065d5a8b001d043061147a31e02418e1f8eef6b41",
        {4, 5}, set(),
    ),
    "SOI_Routes_over_glaciers": (
        "9e62dc453918c63291a557d45fce21c2edfb1016febb870ebd058fa493d6a4de",
        {42, 190}, {243},
    ),
}


def checked_line(line):
    """Drop only components whose vertices all coincide."""
    if line is None or line.is_empty or line.geom_type not in ("LineString", "MultiLineString"):
        raise ValueError("Expected a nonempty line")
    if line.is_valid:
        return line
    kept = []
    for part in get_parts(line):
        if part.is_valid and not part.is_empty:
            kept.append(part)
        elif len(set(part.coords)) != 1:
            raise ValueError("Unexpected invalid segment")
    if not kept:
        return None
    result = MultiLineString(kept)
    if not result.is_valid:
        raise ValueError("Unresolved invalid geometry")
    return result


def build(source, output):
    digest, expected_excluded, expected_trimmed = SOURCES[source.stem]
    if hashlib.sha256(source.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unreviewed source version for {source.name}")
    raw = pq.read_table(source)
    ids = raw["OBJECTID" if "OBJECTID" in raw.column_names else "objectid"].to_pylist()
    if len(set(ids)) != len(ids) or None in ids:
        raise ValueError("Missing or repeated object ID")
    excluded, trimmed = set(), set()
    indices, geometries, boxes = [], [], []
    kinds = set()
    for index, (key, wkb) in enumerate(zip(ids, raw["geometry"].to_pylist(), strict=True)):
        line = from_wkb(wkb)
        checked = checked_line(line)
        if checked is None:
            excluded.add(key)
            continue
        if checked is not line:
            trimmed.add(key)
            wkb = to_wkb(checked)
        indices.append(index)
        geometries.append(wkb)
        boxes.append(dict(zip(("xmin", "ymin", "xmax", "ymax"), checked.bounds)))
        kinds.add(checked.geom_type)
    if (excluded, trimmed) != (expected_excluded, expected_trimmed):
        raise ValueError("Unexpected change in affected objects")

    result = raw.take(indices)
    for name, values in (("geometry", geometries), ("bbox", boxes)):
        field = result.schema.field(name)
        result = result.set_column(result.column_names.index(name), field, pa.array(values, field.type))
    metadata = dict(raw.schema.metadata)
    geo = json.loads(metadata[b"geo"])
    column = geo["columns"]["geometry"]
    column["geometry_types"] = sorted(kinds)
    column["bbox"] = [min(b["xmin"] for b in boxes), min(b["ymin"] for b in boxes),
                      max(b["xmax"] for b in boxes), max(b["ymax"] for b in boxes)]
    metadata[b"geo"] = json.dumps(geo, separators=(",", ":")).encode()
    result = result.replace_schema_metadata(metadata)
    result.validate(full=True)

    target = output / ("cleaned-" + source.name)
    with target.open("xb") as stream:
        pq.write_table(result, stream, compression="zstd")
    print(f"{source.name}  {len(raw)} input, {len(excluded)} excluded, "
          f"{len(trimmed)} trimmed, {len(result)} retained")
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Directory with original Parquet downloads")
    parser.add_argument("output", type=Path, help="Directory for new GeoParquet files")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for layer in SOURCES:
        build(args.source / (layer + ".parquet"), args.output)
