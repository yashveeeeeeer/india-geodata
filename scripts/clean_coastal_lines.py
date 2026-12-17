"""Write separate coastal line extracts, omitting only point collapses."""

import argparse
import hashlib
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import shapely


# Offsets are zero-based and valid only for the exact pinned Parquet file.
LAYERS = {
    "Bharatmaps_Parivesh_CRZ2019_Regulatory_Lines.parquet": (
        "a3d76f776ed3f4f8034a329144a992daa893d12bac29790713ab6f754029b9b3",
        {2382, 4367},
    ),
    "Bharatmaps_Parivesh_CRZ_Regulatory_Lines.parquet": (
        "e412cc638735b3cfa34789ab5a08033f535324dce7d526ccd44ab02d7a94d92c",
        {1084, 5195, 6684, 7092, 7283, 7732, 9883, 10126, 10244, 10260, 10929,
         11694, 11973, 14560, 14823, 14990, 15900, 16055, 19211, 21404, 22940, 24785, 27039},
    ),
    "NCSCM_CRZ_Regulation_Lines.parquet": (
        "3b322d7c9aff12c26cbe6229a224818d9c8bc4bbb6c79fcd88237336e56c4ccf",
        {5103, 5104, 8039, 11452, 20581, 21031, 21041, 22518, 22630, 24281, 25935},
    ),
}


def retain(line):
    if line is None or line.is_empty or line.geom_type not in ("LineString", "MultiLineString"):
        raise ValueError("Expected nonempty source linework")
    if line.is_valid:
        return True
    if len(set(map(tuple, shapely.get_coordinates(line)))) != 1:
        raise ValueError("An invalid geometry has more than one position")
    return False


def build(path, output):
    expected_hash, expected_rows = LAYERS[path.name]
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected_hash:
            raise ValueError("Source file has changed. Review the row offsets again.")
    data = pq.read_table(path)
    excluded = set()
    bounds = []
    for batch in data.to_batches(max_chunksize=1024):
        shapes = shapely.from_wkb(batch.column("geometry").to_pylist())
        for line in shapes:
            if not retain(line):
                excluded.add(len(bounds))
                bounds.append(None)
            else:
                bounds.append(line.bounds)
    if excluded != expected_rows:
        raise ValueError(f"Unexpected exclusions for {path.name}")
    kept = data.filter(pa.array([b is not None for b in bounds]))
    extent = list(zip(*(b for b in bounds if b is not None)))
    measured = [min(extent[0]), min(extent[1]), max(extent[2]), max(extent[3])]
    geo = json.loads(data.schema.metadata[b"geo"])["columns"]["geometry"]
    if measured != geo["bbox"]:
        raise ValueError("The retained extent differs from the source")
    kept.validate(full=True)
    with (output / ("cleaned-" + path.name)).open("xb") as stream:
        pq.write_table(kept, stream, compression="zstd")
    print(f"{path.name}  {len(data)} original, {len(excluded)} withheld, {len(kept)} retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for filename in LAYERS:
        build(args.source / filename, args.output)