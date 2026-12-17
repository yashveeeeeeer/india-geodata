"""Repair the Cuddalore ring in separate 2012-2024 district VIIRS GeoJSON files."""

import argparse
import hashlib
import json
import math
from pathlib import Path

from shapely import is_valid_reason, make_valid
from shapely.geometry import mapping, shape


METADATA = Path(__file__).resolve().parents[1] / "data/remote-sensing/nightlights/metadata.json"


def checked_geometry(original):
    if original.geom_type != "MultiPolygon" or not is_valid_reason(original).startswith("Ring Self-intersection"):
        raise ValueError("Expected the archived ring self-intersection")
    fixed = make_valid(original)
    if (fixed.geom_type != "MultiPolygon" or not fixed.is_valid or fixed.is_empty
            or len(fixed.geoms) != len(original.geoms) or fixed.bounds != original.bounds
            or not original.boundary.equals(fixed.boundary)
            or not math.isclose(original.area, fixed.area, rel_tol=1e-12)):
        raise ValueError("Repair would change the district footprint")
    return fixed


def repair(source, year, expected):
    if hashlib.sha256(source).hexdigest() != expected:
        raise ValueError(f"Unexpected source for {year}")
    # Preserve every byte outside the one geometry, including numeric precision.
    marker = b'"district_id": "617"'
    if source.count(marker) != 1:
        raise ValueError("Expected one row for district 617")
    index = source.index(marker)
    start = source.rindex(b"\n", 0, index) + 1
    end = source.index(b"\n", index)
    row = source[start:end].rstrip(b"\r,")
    feature = json.loads(row)
    p = feature["properties"]
    if (p["district_name"], p["state_name"], p["year"]) != ("Cuddalore", "Tamil Nadu", year):
        raise ValueError("Unexpected district or year")
    repaired = checked_geometry(shape(feature["geometry"]))
    position = row.index(b'"geometry": ') + len(b'"geometry": ')
    geometry, length = json.JSONDecoder().raw_decode(row[position:].decode("utf-8"))
    if geometry != feature["geometry"]:
        raise ValueError("Ambiguous geometry field")
    # This object contains only ASCII geometry keys and numeric coordinates.
    replacement = json.dumps(mapping(repaired), allow_nan=False, separators=(",", ":")).encode()
    return source[:start + position] + replacement + source[start + position + length:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    files = {r["filename"]: r for r in json.loads(METADATA.read_bytes())["files"]}
    for year in range(2012, 2025):
        name = f"nightlights_districts_{year}.geojson"
        target = "cleaned-" + name
        data = repair((args.source / name).read_bytes(), year, files[name]["sha256"])
        if hashlib.sha256(data).hexdigest() != files[target]["sha256"]:
            raise ValueError(f"Unexpected output for {year}. Check the pinned build environment.")
        with (args.output / target).open("xb") as stream:
            stream.write(data)


if __name__ == "__main__":
    main()
