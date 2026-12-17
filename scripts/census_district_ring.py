"""Build the original Census 2011 district ZIP and a separate Cuddalore repair."""

import argparse
from collections import Counter
import hashlib
import io
from itertools import pairwise
from pathlib import Path
from struct import iter_unpack, pack, pack_into, unpack_from
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pyogrio
import shapely as sh

from admin_polygon_edges import verify_edges


ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = "data/administrative/districts/census-2011"
ORIGINAL = "92bf833f30ae9908edcf269831c5ad7ae42d216f4c00642b0f0fc4cc084ae85c"
NAME = "districts-census-2011.zip"
README = """# Census 2011 districts with a Cuddalore ring repair

Source: Census of India via DataMeet Maps, Districts
https://github.com/datameet/maps/blob/master/Districts/README.md
Attribution: DataMeet contributors, CC BY 2.5 India
https://creativecommons.org/licenses/by/2.5/in/

India Geodata, 17 December 2026. The two loops touching the
Cuddalore exterior at repeated vertices are now interior rings.
All original edges, attributes, projection and row order remain.
The record offsets were rebuilt. Optional spatial indexes are omitted.

There are 640 district codes and one code-zero Data Not Available
record. Do not use that record as a district. This is the 2011 edition.

Original ZIP and rebuild instructions:
https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/districts
"""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def split_shell(ring):
    """Separate the two loops using only the existing directed edges."""
    require(ring[0] == ring[-1], "Unclosed ring")
    repeats = [p for p, count in Counter(ring[:-1]).items() if count > 1]
    require(len(repeats) == 2, "Expected two repeated vertices")
    # The smaller loop is nested in the longer traverse of the exterior.
    a, b = [i for i, p in enumerate(ring[:-1]) if p == repeats[0]]
    c, d = [i for i, p in enumerate(ring[:-1]) if p == repeats[1]]
    require(0 < a < c < d < b, "Unexpected loop order")
    parts = [ring[a:c] + ring[d:b + 1], ring[c:d + 1], ring[b:] + ring[1:a + 1]]
    require(all(p[0] == p[-1] for p in parts), "Unclosed split")
    require(Counter(pairwise(ring)) == Counter(e for p in parts for e in pairwise(p)),
            "Directed edge mismatch")
    return parts


def change_record(body):
    kind, = unpack_from("<i", body)
    count, points = unpack_from("<ii", body, 36)
    require((kind, count, points) == (5, 3, 834), "Unexpected source record")
    offsets = [*unpack_from("<3i", body, 44), points]
    coords = list(iter_unpack("<dd", body[56:]))
    rings = [coords[i:j] for i, j in pairwise(offsets)]
    parts = split_shell(rings[0]) + rings[1:]
    result = bytearray(body[:36])
    result.extend(pack("<ii", len(parts), sum(map(len, parts))))
    offset = 0
    for ring in parts:
        result.extend(pack("<i", offset))
        offset += len(ring)
    for ring in parts:
        for point in ring:
            result.extend(pack("<dd", *point))
    return result


def rebuild(files):
    source = files["2011_Dist.shp"]
    shp = bytearray(source[:100])
    shx = bytearray(files["2011_Dist.shx"][:100])
    pos = 100
    for number in range(1, 642):
        index, words = unpack_from(">ii", source, pos)
        require(index == number, "Unexpected record order")
        end = pos + 8 + 2 * words
        body = source[pos + 8:end]
        if number == 124:
            body = change_record(body)
        shx.extend(pack(">ii", len(shp) // 2, len(body) // 2))
        shp.extend(pack(">ii", number, len(body) // 2))
        shp.extend(body)
        pos = end
    require(pos == len(source), "Unexpected record count")
    for data in (shp, shx):
        pack_into(">i", data, 24, len(data) // 2)
    return {"2011_Dist.shp": shp, "2011_Dist.shx": shx,
            "2011_Dist.dbf": files["2011_Dist.dbf"], "2011_Dist.prj": files["2011_Dist.prj"],
            "README.md": README.encode("utf-8")}


def archive(files):
    with io.BytesIO() as output:
        with ZipFile(output, "w") as z:
            for name, data in sorted(files.items()):
                info = ZipInfo(name, date_time=(2000, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.compress_type = ZIP_DEFLATED
                z.writestr(info, data)
        return output.getvalue()


def verify(raw, cleaned):
    def read(data):
        with ZipFile(io.BytesIO(data)) as z:
            require(z.testzip() is None, "Corrupt ZIP")
        meta, _, blobs, fields = pyogrio.raw.read(data)
        require(meta["crs"] == "EPSG:4326", "Unexpected CRS")
        require(len(blobs) == 641, "Row count changed")
        return list(meta["fields"]), list(zip(*fields)), blobs

    names, rows, before = read(raw)
    columns, actual, after = read(cleaned)
    require(names == columns and rows == actual, "Attributes changed")
    require(rows[123] == ("Cuddalore", "Tamil Nadu", 33, 16, 617), "Unexpected district")
    require(sorted(r[-1] for r in rows) == list(range(641)), "Unexpected codes")
    require([i for i, (a, b) in enumerate(zip(before, after)) if a != b] == [123],
            "Other geometry changed")
    require([i for i, b in enumerate(before) if not sh.from_wkb(b).is_valid] == [123],
            "Unexpected input validity")
    require(all(g.is_valid and not g.is_empty and g.area > 0 for g in sh.from_wkb(after)),
            "Invalid output")
    old, new = sh.from_wkb(before[123]), sh.from_wkb(after[123])
    require(old.bounds == new.bounds and old.boundary.equals(new.boundary)
            and verify_edges(old, new) == 0, "Boundary changed")
    for method in ("linework", "structure"):
        require(sh.make_valid(old, method=method).equals(new), "Disagreement with " + method)


def build(output):
    paths = subprocess.check_output(["git", "ls-tree", "--name-only", "HEAD:" + DIRECTORY],
                                    cwd=ROOT).decode().splitlines()
    files = {n: subprocess.check_output(["git", "show", f"HEAD:{DIRECTORY}/{n}"], cwd=ROOT)
             for n in paths}
    raw = archive(files)
    require(hashlib.sha256(raw).hexdigest() == ORIGINAL, "Source bundle hash differs")
    cleaned = archive(rebuild(files))
    verify(raw, cleaned)
    output.mkdir(parents=True, exist_ok=False)
    for name, data in ((NAME, raw), ("cleaned-" + NAME, cleaned)):
        with (output / name).open("xb") as stream:
            stream.write(data)
        print(name, hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
