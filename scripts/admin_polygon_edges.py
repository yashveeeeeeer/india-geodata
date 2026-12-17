"""Check even-odd boundaries independently with rational segment arithmetic."""

from fractions import Fraction
from itertools import combinations, pairwise


def edges(geometry):
    """A repeated edge toggles the same area twice, including retraced spurs."""
    result = set()
    parts = geometry.geoms if geometry.geom_type == "MultiPolygon" else [geometry]
    for part in parts:
        for ring in [part.exterior, *part.interiors]:
            for a, b in pairwise(ring.coords):
                if a != b:
                    edge = (a, b) if a < b else (b, a)
                    if edge in result:
                        result.remove(edge)
                    else:
                        result.add(edge)
    return result


def rational(p):
    return tuple(map(Fraction, p))


def sub(a, b):
    return a[0] - b[0], a[1] - b[1]


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def intersection(first, second):
    a, b = first
    c, d = second
    u, v = sub(b, a), sub(d, c)
    det = cross(u, v)
    if not det:
        return None
    delta = sub(c, a)
    t = cross(delta, v) / det
    s = cross(delta, u) / det
    if 0 <= t <= 1 and 0 <= s <= 1:
        return a[0] + t * u[0], a[1] + t * u[1]
    return None


def split_edges(segments, vertices):
    result = set()
    for a, b in segments:
        a, b = sorted((a, b))
        direction = sub(b, a)
        points = [p for p in vertices if a < p < b and cross(direction, sub(p, a)) == 0]
        for edge in pairwise([a, *sorted(points), b]):
            result.symmetric_difference_update({edge})
    return result


def verify_edges(original, cleaned, *, convert=rational, include_source_vertices=False):
    """Remove unchanged edges first. Prove both residuals cover the same odd edges."""
    before, after = edges(original), edges(cleaned)
    raw = before - after
    built = after - before
    if not raw and not built:
        return 0
    src = [(convert(a), convert(b)) for a, b in raw]
    vertices = {p for edge in src for p in edge}
    introduced = {p for edge in built for p in edge} - {p for edge in raw for p in edge}
    if introduced and include_source_vertices:
        # A junction may lie on an otherwise unchanged edge. Cancelling
        # common segments above must not erase its known source coordinates.
        existing = introduced & {p for edge in before for p in edge}
        vertices.update(map(convert, existing))
        introduced -= existing
    crossings = set()
    if introduced:
        for first, second in combinations(src, 2):
            point = intersection(first, second)
            if point is not None:
                crossings.add(point)
    exact = {}
    for p in introduced:
        matches = [q for q in crossings if max(abs(p[i] - float(q[i])) for i in (0, 1)) < 1e-12]
        if len(matches) != 1:
            raise ValueError(f"Cannot prove a unique source crossing at {p}")
        exact[p] = matches[0]
    if len(set(exact.values())) != len(exact):
        raise ValueError("Multiple vertices represent one crossing")
    vertices.update(exact.values())
    dst = [(exact.get(a, convert(a)), exact.get(b, convert(b))) for a, b in built]
    if split_edges(src, vertices) != split_edges(dst, vertices):
        raise ValueError("Boundary edges differ after splitting at source intersections")
    return len(introduced)
