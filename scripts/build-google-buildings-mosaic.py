"""Build the 2023 India mosaic from its original index and 13 local PMTiles files."""

import argparse
import hashlib
import json
import math
from pathlib import Path

from pmtiles.reader import MmapSource, Reader, deserialize_directory
from pmtiles.tile import tileid_to_zxy


STEM = "google-open-buildings-india-2023"
ORIGINAL = "e0463a1353fdc8499491fc81352d3afebced8be4b582286a5b3903fdad2faecb"
BOUNDS = ("min_lon_e7", "min_lat_e7", "max_lon_e7", "max_lat_e7")


def tile_bounds(read, header):
    """Read the tile directories without decompressing the building features."""
    info = Reader(read).header()
    for key in ("min_zoom", "max_zoom"):
        if info[key] != header[key]:
            raise ValueError("The tile zoom range does not match the source index")

    def addresses(block):
        for entry in deserialize_directory(block):
            if entry.run_length:
                yield from range(entry.tile_id, entry.tile_id + entry.run_length)
            else:
                yield from addresses(read(info["leaf_directory_offset"] + entry.offset, entry.length))

    # Tile edges at different zooms share the same normalized Mercator grid.
    west = north = 1
    east = south = 0
    count = 0
    for index in addresses(read(info["root_offset"], info["root_length"])):
        z, x, y = tileid_to_zxy(index)
        if not header["min_zoom"] <= z <= header["max_zoom"]:
            raise ValueError("Unexpected zoom level")
        scale = 1 << z
        west = min(west, x / scale)
        north = min(north, y / scale)
        east = max(east, (x + 1) / scale)
        south = max(south, (y + 1) / scale)
        count += 1
    if not count or count != info["addressed_tiles_count"]:
        raise ValueError("PMTiles directory count mismatch")

    def lat(y):
        return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y))))

    return (360 * west - 180, lat(south), 360 * east - 180, lat(north))


def extend(header, bounds):
    for key, value in zip(BOUNDS, bounds):
        edge = value * 10_000_000
        # Existing joins between adjacent slices use truncated E7 coordinates.
        if key.startswith("min") and edge < header[key] - 1:
            header[key] = math.floor(edge)
        if key.startswith("max") and edge > header[key] + 1:
            header[key] = math.ceil(edge)


def build(path):
    source = path.read_bytes()
    if hashlib.sha256(source).hexdigest() != ORIGINAL:
        raise ValueError("Expected the original 2023 India mosaic")
    index = json.loads(source)
    for name, part in index["slices"].items():
        header = part["header"]
        with (path.parent / name).open("rb") as stream:
            bounds = tile_bounds(MmapSource(stream), header)
        extend(header, bounds)
        # The overview includes the whole world at zoom 0.
        if header["min_zoom"] > 0:
            extend(index["header"], bounds)
    return index


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Folder containing the original mosaic and PMTiles")
    folder = parser.parse_args().directory
    result = build(folder / (STEM + ".mosaic.json"))
    with (folder / (STEM + ".checked.mosaic.json")).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, ensure_ascii=False)
        out.write("\n")
