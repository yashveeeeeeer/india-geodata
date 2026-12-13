"""Summarise SRTM GL1 elevation posts and Horn slopes by Census 2011 district."""
import argparse
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
import shapely
from pyproj import Geod
from rasterio.features import geometry_mask

from india_release import digest, districts, manifest, outline, table

N = 3600
VOID = -32768
MISSING = {"N11E071", "N11E074", "N12E071"}
BASE = "https://opentopography.s3.sdsc.edu/raster/SRTM_GL1/SRTM_GL1_srtm/"


def tile_name(x, y):
    return f"N{y:02d}E{x:03d}"


def index():
    india = outline()
    bounds = {(x, y): shapely.box(x, y, x + 1, y + 1)
              for y in range(6, 38) for x in range(68, 98)}
    return {xy: tile_name(*xy) for xy, box in bounds.items() if india.intersects(box)}


def read_posts(x, y, paths):
    # Keep north and west edges. East and south edges supply neighbouring samples.
    posts = np.full((N + 2, N + 2), VOID, dtype="int16")
    with rasterio.open(paths[x, y]) as ds:
        if (ds.shape != (N + 1, N + 1) or ds.crs.to_epsg() != 4326 or ds.nodata != VOID
                or not np.allclose(ds.xy(0, 0), (x, y + 1), atol=1e-8, rtol=0)
                or not np.allclose(ds.xy(N, N), (x + 1, y), atol=1e-8, rtol=0)):
            raise ValueError(ds.name)
        posts[1:, 1:] = ds.read(1)
    # The outermost shared post in each adjacent tile repeats our own edge.
    for xy, window, target in [
        ((x - 1, y), ((0, N + 1), (N - 1, N)), posts[1:, :1]),
        ((x, y + 1), ((N - 1, N), (0, N + 1)), posts[:1, 1:]),
        ((x - 1, y + 1), ((N - 1, N), (N - 1, N)), posts[:1, :1]),
    ]:
        if xy in paths:
            with rasterio.open(paths[xy]) as other:
                target[:] = other.read(1, window=window)
    return posts


def slope_hundredths(posts, y):
    """Use local WGS84 spacing. Reject incomplete 3 by 3 neighbourhoods."""
    lat = y + 1 - np.arange(N) / N
    lon = np.zeros(N)
    geod = Geod(ellps="WGS84")
    dx = geod.inv(lon, lat, lon + 1 / N, lat)[2]
    dy = geod.inv(lon, lat - 0.5 / N, lon, lat + 0.5 / N)[2]
    out = np.empty((N, N), dtype="int16")
    for start in range(0, N, 180):
        end = start + 180
        v = posts[start:end + 2].astype("float64")
        v[v == VOID] = np.nan
        gx = (v[:-2, 2:] - v[:-2, :-2] + 2 * (v[1:-1, 2:] - v[1:-1, :-2])
              + v[2:, 2:] - v[2:, :-2]) / (8 * dx[start:end, None])
        gy = (v[2:, :-2] - v[:-2, :-2] + 2 * (v[2:, 1:-1] - v[:-2, 1:-1])
              + v[2:, 2:] - v[:-2, 2:]) / (8 * dy[start:end, None])
        angle = np.degrees(np.arctan(np.sqrt(gx * gx + gy * gy)))
        ok = np.isfinite(angle) & np.isfinite(v[1:-1, 1:-1])
        out[start:end] = np.where(ok, np.rint(angle * 100), -1)
    return out


def summarise(xy, paths, regions, tree):
    x, y = xy
    tile = shapely.box(x, y, x + 1, y + 1)
    ids = tree.query(tile, predicate="intersects")
    if not len(ids):
        return []
    transform = rasterio.Affine(1 / N, 0, x - 0.5 / N, 0, -1 / N, y + 1 + 0.5 / N)
    if xy in paths:
        posts = read_posts(x, y, paths)
        slope = slope_hundredths(posts, y)
    result = []
    for i in ids:
        geom = regions[i]
        left, bottom, right, top = geom.bounds
        a = max(0, math.floor((y + 1 - top) * N))
        b = min(N, math.ceil((y + 1 - bottom) * N) + 1)
        c = max(0, math.floor((left - x) * N))
        d = min(N, math.ceil((right - x) * N) + 1)
        if a >= b or c >= d:
            continue
        mask = geometry_mask([geom], (b - a, d - c), transform * rasterio.Affine.translation(c, a),
                             invert=True)
        elev = angles = np.array([], dtype=int)
        if xy in paths:
            values = posts[1 + a:1 + b, 1 + c:1 + d][mask]
            values = values[values != VOID]
            if len(values) and (values.min() < -1000 or values.max() > 10000):
                raise ValueError((xy, values.min(), values.max()))
            elev = np.bincount(values + 1000)
            values = slope[a:b, c:d][mask]
            angles = np.bincount(values[values >= 0])
        result.append((i, int(mask.sum()), elev, angles))
    return result


def quantile(hist, fraction, offset=0, scale=1):
    cumulative = hist.cumsum()
    if cumulative[-1] == 0:
        return None
    rank = math.ceil(fraction * cumulative[-1])
    return (int(np.searchsorted(cumulative, rank)) - offset) / scale


def build(source, out, workers):
    tiles = index()
    if len(tiles) != 394 or not MISSING.issubset(tiles.values()):
        raise ValueError("Review the SRTM tile inventory")
    paths = {xy: source / (name + ".tif") for xy, name in tiles.items() if name not in MISSING}
    out.mkdir(parents=True, exist_ok=True)
    frame = districts().sort_values("district_id").reset_index(drop=True)
    regions = shapely.intersection(frame.geometry.to_numpy(), outline())
    tree = shapely.STRtree(regions)
    cells = np.zeros(len(frame), dtype="int64")
    heights = np.zeros((len(frame), 11001), dtype="int64")
    slopes = np.zeros((len(frame), 9001), dtype="int64")
    with ThreadPoolExecutor(workers) as pool:
        jobs = pool.map(lambda xy: summarise(xy, paths, regions, tree), tiles)
        for n, parts in enumerate(jobs, 1):
            for i, count, elev, angles in parts:
                cells[i] += count
                heights[i, :len(elev)] += elev
                slopes[i, :len(angles)] += angles
            if n % 25 == 0:
                print(n, "tiles processed", flush=True)
    df = frame.drop(columns="geometry")
    df["posts"] = cells
    df["elevation_posts"] = heights.sum(axis=1)
    df["slope_posts"] = slopes.sum(axis=1)
    if not ((df.slope_posts <= df.elevation_posts) & (df.elevation_posts <= df.posts)).all():
        raise ValueError("Invalid coverage counts")
    for pct in (5, 50, 95):
        df[f"elevation_p{pct:02d}_m"] = pd.array(
            [quantile(h, pct / 100, offset=1000) for h in heights], dtype="Int64")
    df["slope_p50_deg"] = [quantile(s, 0.5, scale=100) for s in slopes]
    table(out / "district-terrain.csv", df)
    inventory = [dict(tile=name, available=xy in paths,
                      url=BASE + name + ".tif" if xy in paths else "",
                      sha256=digest(paths[xy]) if xy in paths else "")
                 for xy, name in tiles.items()]
    table(out / "srtm-tiles.csv", pd.DataFrame(inventory))
    manifest(out, paths.values(), dict(districts=len(df), tiles=len(paths), absent=sorted(MISSING),
             elevation_districts=int(df.elevation_posts.gt(0).sum()),
             slope_districts=int(df.slope_posts.gt(0).sum()), posts=int(df.posts.sum()),
             elevations=int(df.elevation_posts.sum()), slopes=int(df.slope_posts.sum())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    build(**vars(parser.parse_args()))
