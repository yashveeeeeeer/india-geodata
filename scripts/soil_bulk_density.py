#!/usr/bin/env python3
"""Extract SoilGrids 2.0 bulk density from original 250 m WebDAV tiles.

No REST API, sign-in, interpolation, or new modelling is used. Downloaded source
bytes remain unchanged in the cache. See data/environment/soil-bulk-density.
"""

import argparse
import copy
import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET

import numpy as np
import requests
import rasterio
from affine import Affine
from pyproj import Transformer
from rasterio.windows import Window
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE = "https://files.isric.org/soilgrids/latest/data/bdod/"
DEPTHS = ("0-5cm", "5-15cm", "15-30cm", "30-60cm", "60-100cm", "100-200cm")
STATS = {"mean": "mean", "median": "Q0.5", "q05": "Q0.05", "q95": "Q0.95"}
SOURCE_CRS = "+proj=igh +datum=WGS84 +units=m +no_defs"
TO_NATIVE = Transformer.from_crs("EPSG:4326", SOURCE_CRS, always_xy=True)
TO_WGS84 = Transformer.from_crs(SOURCE_CRS, "EPSG:4326", always_xy=True)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class SourceCache:
    def __init__(self, directory):
        self.root = Path(directory).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.records = {}
        self.session = requests.Session()
        self.session.mount("https://", HTTPAdapter(max_retries=Retry(
            total=4, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504))))

    def fetch(self, relative):
        relative = relative.removeprefix("./")
        parts = PurePosixPath(relative)
        if parts.is_absolute() or ".." in parts.parts or ":" in relative or "\\" in relative:
            raise ValueError("Unsafe source path")
        path = self.root.joinpath(*parts.parts)
        sidecar = path.with_name(path.name + ".source.json")
        if path.exists() and sidecar.exists():
            record = json.loads(sidecar.read_text(encoding="utf-8"))
            if record["sha256"] != sha256(path):
                raise ValueError(f"Cache checksum mismatch: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            with self.session.get(BASE + relative, timeout=(20, 120), stream=True) as response:
                response.raise_for_status()
                temporary = path.with_name(path.name + ".part")
                with temporary.open("wb") as stream:
                    for block in response.iter_content(1024 * 1024):
                        stream.write(block)
                record = {"url": response.url, "retrieved_at": datetime.now(timezone.utc).isoformat(),
                          "last_modified": response.headers.get("Last-Modified"),
                          "etag": response.headers.get("ETag"), "sha256": sha256(temporary),
                          "bytes": temporary.stat().st_size}
                temporary.replace(path)
                sidecar.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        self.records[relative] = record
        return path


def load_layer(cache, depth, statistic):
    name = f"bdod_{depth}_{STATS[statistic]}"
    root = ET.parse(cache.fetch(name + ".vrt")).getroot()
    transform = Affine.from_gdal(*map(float, root.findtext("GeoTransform").split(",")))
    if transform.a != 250 or transform.e != -250 or transform.b or transform.d:
        raise ValueError("Unexpected source grid; review upstream changes before extracting")
    band = root.find("VRTRasterBand")
    if band.get("dataType") != "Int16" or band.findtext("NoDataValue") != "-32768":
        raise ValueError("Unexpected source type or nodata")
    return name, root, transform


def source_window(source):
    rect = source.find("DstRect").attrib
    return tuple(float(rect[key]) for key in ("xOff", "yOff", "xSize", "ySize"))


def overlaps(rect, window):
    x, y, width, height = rect
    return (x < window.col_off + window.width and x + width > window.col_off
            and y < window.row_off + window.height and y + height > window.row_off)


def subset_vrt(cache, name, root, windows, dry_run=False):
    """Retain the original VRT grid and source rectangles, including fractional offsets."""
    root = copy.deepcopy(root)
    band = root.find("VRTRasterBand")
    selected = []
    for source in list(band):
        if source.tag not in ("ComplexSource", "SimpleSource"):
            continue
        if any(overlaps(source_window(source), window) for window in windows):
            filename = source.find("SourceFilename")
            relative = filename.text.removeprefix("./")
            selected.append(relative)
            if not dry_run:
                filename.text = cache.fetch(relative).as_posix()
                filename.set("relativeToVRT", "0")
        else:
            band.remove(source)
    # Do not let GDAL read global overviews for this subset.
    for overview in list(band.findall("Overview")):
        band.remove(overview)
    local = cache.root / (name + ".subset.vrt")
    if not dry_run:
        ET.ElementTree(root).write(local, encoding="utf-8", xml_declaration=True)
    return local, selected


def read_points(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        points = list(csv.DictReader(stream))
    if not points:
        raise ValueError("Input CSV has no rows")
    for index, point in enumerate(points, 1):
        lon, lat = float(point["longitude"]), float(point["latitude"])
        if not (math.isfinite(lon) and math.isfinite(lat) and -180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError(f"Invalid WGS84 coordinate at row {index}")
        # Explicitly named columns avoid silently swapping latitude and longitude.
        point.update(longitude=lon, latitude=lat, id=point.get("id") or str(index))
    return points


def raw_and_scaled(value):
    return (None, None) if np.ma.is_masked(value) else (int(value), int(value) / 100.0)


def sample_layer(cache, name, root, transform, points, depth, statistic):
    native = [TO_NATIVE.transform(p["longitude"], p["latitude"]) for p in points]
    windows = []
    for x, y in native:
        col, row = ~transform * (x, y)
        windows.append(Window(math.floor(col), math.floor(row), 1, 1))
    path, _ = subset_vrt(cache, name, root, windows)
    rows = []
    with rasterio.open(path) as dataset:
        for point, xy, value in zip(points, native, dataset.sample(native, masked=True)):
            raw, scaled = raw_and_scaled(value[0])
            row, col = dataset.index(*xy)
            center_x, center_y = dataset.xy(row, col)
            center_lon, center_lat = TO_WGS84.transform(center_x, center_y)
            rows.append({"id": point["id"], "longitude": point["longitude"], "latitude": point["latitude"],
                         "depth_cm": depth.removesuffix("cm"), "statistic": statistic,
                         "bdod_cg_cm3": raw, "bulk_density_g_cm3": scaled,
                         "status": "nodata" if raw is None else "ok", "source_layer": name,
                         "cell_longitude": center_lon, "cell_latitude": center_lat})
    return rows


def bbox_window(bbox, transform):
    west, south, east, north = bbox
    if not (-180 <= west < east <= 180 and -90 < south < north < 90):
        raise ValueError("Use west south east north in WGS84 without crossing the antimeridian")
    left, bottom, right, top = TO_NATIVE.transform_bounds(*bbox, densify_pts=101)
    col0, row0 = ~transform * (left, top)
    col1, row1 = ~transform * (right, bottom)
    return Window(math.floor(col0), math.floor(row0), math.ceil(col1)-math.floor(col0), math.ceil(row1)-math.floor(row0))


def download_layer(cache, name, root, transform, bbox, output, dry_run):
    window = bbox_window(bbox, transform)
    path, selected = subset_vrt(cache, name, root, [window], dry_run)
    plan = {"layer": name, "source_tiles": len(selected), "width": window.width,
            "height": window.height, "uncompressed_output_bytes": int(window.width * window.height * 2)}
    print(json.dumps(plan), flush=True)
    if dry_run:
        return plan
    target = output / (name + ".tif")
    with rasterio.open(path) as source:
        profile = dict(driver="GTiff", width=int(window.width), height=int(window.height), count=1,
                       dtype="int16", nodata=-32768, crs=source.crs,
                       transform=source.window_transform(window), compress="deflate", predictor=2,
                       tiled=True, blockxsize=256, blockysize=256, BIGTIFF="IF_SAFER")
        with rasterio.open(target, "w", **profile) as destination:
            for _, block in destination.block_windows(1):
                source_block = Window(window.col_off + block.col_off, window.row_off + block.row_off,
                                      block.width, block.height)
                destination.write(source.read(1, window=source_block, boundless=True, fill_value=-32768), 1, window=block)
            destination.update_tags(source_layer=name, units="cg/cm3", conversion_to_g_cm3="divide by 100",
                                    source="ISRIC SoilGrids 2.0", license="CC BY 4.0",
                                    extent="Projected envelope of requested WGS84 bbox; no country mask")
    plan.update(file=target.name, sha256=sha256(target), bytes=target.stat().st_size)
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("sample", "download"))
    parser.add_argument("--points", type=Path, help="CSV with longitude,latitude and optional id")
    parser.add_argument("--bbox", type=float, nargs=4, metavar=("WEST", "SOUTH", "EAST", "NORTH"))
    parser.add_argument("--depth", nargs="+", required=True, choices=(*DEPTHS, "all"))
    parser.add_argument("--stat", nargs="+", default=list(STATS), choices=tuple(STATS))
    parser.add_argument("--output", type=Path, required=True, help="CSV path for sample; directory for download")
    parser.add_argument("--cache", type=Path, default=Path(".cache/soilgrids-bdod"))
    parser.add_argument("--dry-run", action="store_true", help="Download mode: fetch VRT indexes only and print tile counts")
    args = parser.parse_args()
    if args.mode == "sample" and (not args.points or args.bbox or args.dry_run):
        parser.error("sample requires --points and does not use --bbox or --dry-run")
    if args.mode == "download" and (not args.bbox or args.points):
        parser.error("download requires --bbox and does not use --points")
    depths = list(DEPTHS) if "all" in args.depth else list(dict.fromkeys(args.depth))
    statistics = list(dict.fromkeys(args.stat))
    cache = SourceCache(args.cache)
    points = read_points(args.points) if args.mode == "sample" else None
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.mode == "download":
        args.output.mkdir(parents=True, exist_ok=True)
    results = []
    for depth in depths:
        for statistic in statistics:
            name, root, transform = load_layer(cache, depth, statistic)
            print(f"Processing {name}", flush=True)
            if points:
                results.extend(sample_layer(cache, name, root, transform, points, depth, statistic))
            else:
                results.append(download_layer(cache, name, root, transform, args.bbox, args.output, args.dry_run))
    if points:
        with args.output.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(results[0]))
            writer.writeheader()
            writer.writerows(results)
    manifest = {"source": "ISRIC SoilGrids 2.0 bdod (rolling latest URL; source hashes below)",
                "created_at": datetime.now(timezone.utc).isoformat(), "license": "CC-BY-4.0",
                "depths": depths, "statistics": statistics, "source_units": "cg/cm3",
                "csv_units": "g/cm3 (numerically equal to kg/dm3)", "conversion_divisor": 100,
                "sampling": "Containing native 250 m grid cell; no interpolation",
                "bbox_wgs84": args.bbox, "country_mask_applied": False,
                "outputs": [{"file": args.output.name, "sha256": sha256(args.output), "rows": len(results)}] if points else results,
                "sources": cache.records}
    manifest_path = args.output.with_suffix(".manifest.json") if points else args.output / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
