"""Build a separate checked copy of the archived India Flood Inventory GeoJSON."""

import argparse
from datetime import datetime
from hashlib import sha256
import json
from math import isclose
from pathlib import Path

from shapely import make_valid
from shapely.geometry import mapping, shape

SOURCE_SHA256 = "74766a467efdef1ff82fcbf1303ac0a0133d095ef711cbe817f29de373217fae"
DUPLICATE = ("UEI-IMD-FL-2015-0100", "Etah")
REPAIRS = {("UEI-IMD-FL-2015-0092", "Cuddalore"), ("UEI-IMD-FL-2015-0093", "Cuddalore")}


def checked_copy(source):
    if sha256(source).hexdigest() != SOURCE_SHA256:
        raise ValueError("Expected the archived 1,006-feature GeoJSON. Review any new source separately.")
    collection = json.loads(source)
    records = {}
    repairs = set()
    duplicates = []
    events = {}
    for feature in collection["features"]:
        props = feature["properties"]
        event = props["FID"]
        key = (event, props["Districts"])
        dates = tuple(datetime.strptime(props[name], "%d-%m-%Y").date() for name in ("StartDate", "EndDate"))
        if events.setdefault(event, dates) != dates or dates[0] > dates[1]:
            raise ValueError(f"Inconsistent dates for {event}")
        if key in records:
            if records[key] != feature:
                raise ValueError(f"Conflicting records for {key}")
            duplicates.append(key)
            continue
        geom = shape(feature["geometry"])
        if not geom.is_valid:
            fixed = make_valid(geom)
            if (key not in REPAIRS or fixed.geom_type != "MultiPolygon" or not fixed.is_valid
                    or fixed.bounds != geom.bounds or not isclose(fixed.area, geom.area, rel_tol=1e-10)):
                raise ValueError(f"Review the geometry for {key}")
            feature["geometry"] = mapping(fixed)
            repairs.add(key)
        records[key] = feature
    if duplicates != [DUPLICATE] or repairs != REPAIRS or len(records) != 1005 or len(events) != 290:
        raise ValueError("The archived event and district counts have changed")
    collection["features"] = list(records.values())
    return collection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    checked = checked_copy(args.original.read_bytes())
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(checked, stream, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        stream.write("\n")


if __name__ == "__main__":
    main()
