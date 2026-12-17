"""Rebuild five DataMeet division TopoJSONs on the original integer grid."""

import argparse
import csv
import hashlib
from collections import Counter
from copy import deepcopy
from itertools import combinations, pairwise
import json
from pathlib import Path

import numpy as np
import pyogrio
import shapely as sh

from admin_polygon_edges import edges, intersection, rational, split_edges


ROOT = Path(__file__).resolve().parents[1]
DIVISIONS = ROOT / "data/administrative/divisions"
FILES = ("bihar", "gujarat-divisions", "haryana", "karnataka", "tamilnadu")


def require(test, message):
    if not test:
        raise ValueError(message)


def features(doc):
    layer, = doc["objects"].values()
    return layer["geometries"]


def decode(doc):
    """Expand joined and reversed arcs before applying any coordinate transform."""
    arcs = [np.cumsum(a, axis=0).tolist() for a in doc["arcs"]] if "transform" in doc else doc["arcs"]

    def ring(indices):
        points = []
        for i in indices:
            arc = arcs[i] if i >= 0 else arcs[~i][::-1]
            require(not points or points[-1] == arc[0], "Disconnected arcs")
            points.extend(arc[1:] if points else arc)
        require(points[0] == points[-1], "Unclosed ring")
        return points

    def polygon(indices):
        outer, *holes = map(ring, indices)
        return sh.Polygon(outer, holes)

    result = []
    for g in features(doc):
        if g["type"] == "Polygon":
            result.append(polygon(g["arcs"]))
        else:
            require(g["type"] == "MultiPolygon", "Unexpected feature")
            result.append(sh.MultiPolygon([polygon(p) for p in g["arcs"]]))
    return result


def rings(g):
    for part in sh.get_parts(g):
        yield part.exterior
        yield from part.interiors


def faces(g):
    """Split the linework and classify faces using crossings of the original rings."""
    lines = list(rings(g))
    regions = sh.get_parts(sh.polygonize(sh.get_parts(sh.union_all(lines))))
    coords = [np.asarray(r.coords) for r in lines]
    x1, y1 = np.concatenate([c[:-1] for c in coords]).T
    x2, y2 = np.concatenate([c[1:] for c in coords]).T
    chosen = []
    for region in regions:
        p = region.representative_point()
        hits = (y1 > p.y) != (y2 > p.y)
        cross = ((x2[hits] - x1[hits]) * (p.y - y1[hits])
                 - (y2[hits] - y1[hits]) * (p.x - x1[hits]))
        require((cross != 0).all(), "Point on an edge")
        if np.sum((cross > 0) == (y2[hits] > y1[hits])) % 2:
            chosen.append(region)
    return sh.union_all(chosen)


def check_grid(raw, result):
    """Compare odd edges in exact source units, including collinear subsegments."""
    left, right = edges(raw), edges(result)
    src = [(rational(a), rational(b)) for a, b in left - right]
    coords = set(map(tuple, sh.get_coordinates(raw)))
    target = right - left
    points = {p for edge in target for p in edge}
    vertices = {p for edge in src for p in edge} | {rational(p) for p in points & coords}
    extra = points - coords
    exact = {}
    if extra:
        crosses = {intersection(a, b) for a, b in combinations(src, 2)}
        crosses.discard(None)
        for p in extra:
            matches = [q for q in crosses if tuple(map(float, q)) == p]
            require(len(matches) == 1, f"Unsupported crossing {p}")
            exact[p] = matches[0]
    vertices.update(exact.values())
    dst = [(exact.get(a, rational(a)), exact.get(b, rational(b))) for a, b in target]
    require(split_edges(src, vertices) == split_edges(dst, vertices), "Grid boundary mismatch")
    return len(extra)


def edge(a, b):
    return (a, b) if a < b else (b, a)


def encode(doc, shapes):
    """Share each common segment once. Keep private stretches as longer arcs."""
    output = deepcopy(doc)
    transform = output.pop("transform")
    shared, arcs = {}, []
    counts = Counter()
    for g in shapes:
        counts.update({edge(a, b) for ring in rings(g)
                       for a, b in pairwise(ring.coords) if a != b})

    def store(points):
        index = len(arcs)
        arcs.append((np.asarray(points) * transform["scale"] + transform["translate"]).tolist())
        return index

    def indices(ring):
        result, private = [], []
        for a, b in pairwise(ring.coords):
            key = edge(a, b)
            if counts[key] < 2:
                if not private:
                    private.append(a)
                private.append(b)
                continue
            if private:
                result.append(store(private))
                private = []
            if key not in shared:
                shared[key] = store(key)
            index = shared[key]
            result.append(index if a < b else ~index)
        if private:
            result.append(store(private))
        return result

    for f, g in zip(features(output), shapes, strict=True):
        parts = [[indices(r) for r in rings(poly)] for poly in sh.get_parts(g)]
        f["type"] = g.geom_type
        f["arcs"] = parts[0] if g.geom_type == "Polygon" else parts
    output["arcs"] = arcs
    return output


def neighbors(doc):
    owners = {}
    for i, g in enumerate(features(doc)):
        parts = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
        for part in parts:
            for ring in part:
                for ref in ring:
                    owners.setdefault(ref if ref >= 0 else ~ref, []).append(i)
    return {pair for group in owners.values() for pair in combinations(group, 2)}


def check_file(source, target):
    doc, out = [json.loads(p.read_bytes()) for p in (source, target)]
    grid = decode(doc)
    actual = decode(out)
    before, after = [pyogrio.raw.read(p) for p in (source, target)]
    require(before[0]["crs"] == after[0]["crs"] == "EPSG:4326", "CRS changed")
    require(np.array_equal(before[0]["fields"], after[0]["fields"]), "Fields changed")
    require(all(np.array_equal(a, b) for a, b in zip(before[3], after[3], strict=True)),
            "Properties or order changed")
    trans = doc["transform"]

    def degrees(g):
        return sh.transform(g, lambda xy: xy * trans["scale"] + trans["translate"])

    results = []
    for i, (x, z, a, b) in enumerate(zip(grid, actual, before[2], after[2], strict=True), 1):
        g = sh.from_wkb(a)
        require(sh.equals_identical(g, degrees(x)), "Input decoding mismatch")
        require(sh.equals_identical(z, sh.from_wkb(b)), "Output decoding mismatch")
        require(z.is_valid and z.area > 0, "Invalid output")
        if g.is_valid:
            require(sh.equals_identical(g, z), "Changed a valid division")
            continue
        fixed = faces(x)
        require(sh.equals_identical(z, degrees(fixed)), "Export mismatch")
        count = check_grid(x, fixed)
        results.append((i, count, sh.is_valid_reason(g)))
    for a, b in combinations(actual, 2):
        require(a.intersection(b).area == 0, "Overlapping outputs")
    require(np.array_equal(sh.total_bounds(sh.from_wkb(before[2])), sh.total_bounds(actual)),
            "Layer bounds changed")
    require(neighbors(doc) == neighbors(out), "Division adjacency changed")
    return results


def build(source, target):
    register = DIVISIONS.parent / "division-checks/layers.csv"
    with register.open(encoding="utf-8", newline="") as stream:
        spec, = [r for r in csv.DictReader(stream) if r["file"] == source.name]
    require(hashlib.sha256(source.read_bytes()).hexdigest() == spec["original_sha256"],
            "Source hash changed")
    doc = json.loads(source.read_bytes())
    shapes = decode(doc)
    fixed = [g if g.is_valid else faces(g) for g in shapes]
    for a, b in zip(shapes, fixed):
        if not a.is_valid:
            check_grid(a, b)
    output = encode(doc, fixed)
    data = (json.dumps(output, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            + "\n").encode("utf-8")
    require(hashlib.sha256(data).hexdigest() == spec["cleaned_sha256"], "Output hash changed")
    with target.open("xb") as stream:
        stream.write(data)
    return check_file(source, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for key in FILES:
        path = DIVISIONS / (key + ".topo.json")
        print(key, build(path, args.output / ("cleaned-" + path.name)))
