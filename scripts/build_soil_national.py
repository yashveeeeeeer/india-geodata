#!/usr/bin/env python3
"""Publish native 250 m SoilGrids bulk density clipped to the existing India outline."""

import argparse
import concurrent.futures
import copy
import json
import math
import threading
import time
import xml.etree.ElementTree as ET
from contextlib import ExitStack
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
import rasterio.features
import rasterio.shutil
import shapely
from rasterio.windows import Window

import soil_bulk_density as soil


def country_geometry(path):
    frame = gpd.read_file(path)
    if frame.crs is None or not frame.geometry.is_valid.all():
        raise ValueError("Country outline must have a CRS and valid geometry")
    # Densify long boundary segments before projecting without simplifying them.
    frame = frame.to_crs(4326)
    frame.geometry = frame.geometry.segmentize(0.01)
    return frame.to_crs(soil.SOURCE_CRS).geometry.union_all()


def native_window(geometry, transform):
    left, bottom, right, top = geometry.bounds
    c0, r0 = ~transform * (left, top)
    c1, r1 = ~transform * (right, bottom)
    return Window(math.floor(c0), math.floor(r0), math.ceil(c1)-math.floor(c0), math.ceil(r1)-math.floor(r0))


def select_tiles(root, transform, support, intersection_cache):
    selected = []
    for source in root.find("VRTRasterBand"):
        if source.tag not in ("ComplexSource", "SimpleSource"):
            continue
        x, y, width, height = soil.source_window(source)
        left, top = transform * (x, y)
        right, bottom = transform * (x+width, y+height)
        bounds = (left, bottom, right, top)
        if bounds not in intersection_cache:
            intersection_cache[bounds] = support.intersects(shapely.box(*bounds))
        if intersection_cache[bounds]:
            selected.append(source.findtext("SourceFilename").removeprefix("./"))
    return selected


def fetch_tiles(cache_dir, paths, workers):
    local = threading.local()
    def fetch(path):
        if not hasattr(local, "cache"):
            local.cache = soil.SourceCache(cache_dir)
        return local.cache.fetch(path)
    done = 0
    started = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(fetch, path): path for path in sorted(set(paths))}
        for future in concurrent.futures.as_completed(futures):
            future.result()
            done += 1
            if done % 100 == 0 or done == len(futures):
                print(f"Source tiles ready: {done}/{len(futures)} ({time.monotonic()-started:.0f}s)", flush=True)


def write_subset(cache_dir, name, root, selected, directory):
    root = copy.deepcopy(root)
    band = root.find("VRTRasterBand")
    selected = set(selected)
    for source in list(band):
        if source.tag == "Overview":
            band.remove(source)
        elif source.tag in ("ComplexSource", "SimpleSource"):
            node = source.find("SourceFilename")
            relative = node.text.removeprefix("./")
            if relative not in selected:
                band.remove(source)
            else:
                node.text = (cache_dir / relative).resolve().as_posix()
                node.set("relativeToVRT", "0")
    path = directory / (name + ".vrt")
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
    return path


def country_mask(geometry, transform, window):
    return rasterio.features.geometry_mask(
        [geometry], out_shape=(int(window.height), int(window.width)),
        transform=rasterio.windows.transform(window, transform), invert=True, all_touched=False)


def build_depth(depth, layers, geometry, mask, boundary_hash, cache_dir, output):
    target = output / f"india-bulk-density-{depth}.tif"
    receipt = output / f"india-bulk-density-{depth}.json"
    source_records = {}
    for layer in layers:
        for relative in [layer["name"] + ".vrt", *layer["tiles"]]:
            path = cache_dir / relative
            source_records[relative] = json.loads(path.with_name(path.name + ".source.json").read_text(encoding="utf-8"))
    if target.exists() and receipt.exists():
        record = json.loads(receipt.read_text(encoding="utf-8"))
        if (record["sha256"] == soil.sha256(target) and record["boundary_sha256"] == boundary_hash
                and record["sources"] == source_records):
            print("Reused verified build", target.name, flush=True)
            return record
        raise ValueError(f"Existing build differs: {target}")
    work = output / "work"
    work.mkdir(exist_ok=True)
    source_paths = [write_subset(cache_dir, layer["name"], layer["root"], layer["tiles"], work) for layer in layers]
    transform = layers[0]["transform"]
    assert all(layer["transform"] == transform for layer in layers)
    window = native_window(geometry, transform)
    temporary = work / (target.stem + ".working.tif")
    inside_pixels = int(mask.sum())
    valid = [0]*4
    ranges = [[32767, -32768] for _ in range(4)]
    with ExitStack() as stack:
        sources = [stack.enter_context(rasterio.open(p)) for p in source_paths]
        profile = dict(driver="GTiff", width=int(window.width), height=int(window.height), count=4,
                       dtype="int16", nodata=-32768, crs=sources[0].crs,
                       transform=sources[0].window_transform(window), compress="deflate", predictor=2,
                       tiled=True, blockxsize=512, blockysize=512, BIGTIFF="IF_SAFER")
        with rasterio.open(temporary, "w", **profile) as dst:
            for _, block in dst.block_windows(1):
                row, col = int(block.row_off), int(block.col_off)
                block_mask = mask[row:row+int(block.height), col:col+int(block.width)]
                source_block = Window(window.col_off + block.col_off, window.row_off + block.row_off, block.width, block.height)
                for i, src in enumerate(sources):
                    arr = (src.read(1, window=source_block)
                           if block_mask.any() else np.full(block_mask.shape, -32768, dtype="int16"))
                    arr[~block_mask] = -32768
                    values = arr[arr != -32768]
                    valid[i] += int(values.size)
                    if values.size:
                        ranges[i][0] = min(ranges[i][0], int(values.min()))
                        ranges[i][1] = max(ranges[i][1], int(values.max()))
                    dst.write(arr, i+1, window=block)
            for i, layer in enumerate(layers, 1):
                dst.set_band_description(i, layer["statistic"])
                dst.update_tags(i, source_layer=layer["name"], units="cg/cm3", conversion_to_g_cm3="divide by 100")
            dst.update_tags(source="ISRIC SoilGrids 2.0, RUN03", depth=depth, license="CC BY 4.0",
                boundary="DataMeet india-soi.geojson", boundary_sha256=boundary_hash,
                masking="Pixel centre inside country outline; source nodata retained", resolution="native 250 m",
                statistics="band 1 mean; band 2 median; band 3 q05; band 4 q95")
    rasterio.shutil.copy(temporary, target, driver="COG", compress="DEFLATE", predictor=2,
                        blocksize=512, overview_resampling="NEAREST", BIGTIFF="IF_SAFER")
    temporary.unlink()
    record = {"file": target.name, "depth": depth, "bands": [l["statistic"] for l in layers],
        "bytes": target.stat().st_size, "sha256": soil.sha256(target), "boundary_sha256": boundary_hash,
        "shape": [int(window.height), int(window.width)], "source_window": list(window.flatten()),
        "inside_outline_pixels": inside_pixels, "valid_pixels": valid, "value_ranges_cg_cm3": ranges,
        "units": "cg/cm3; divide by 100 for g/cm3", "nodata": -32768,
        "sources": source_records}
    receipt.write_text(json.dumps(record, indent=2)+"\n", encoding="utf-8")
    print("Built", target.name, record["bytes"], "bytes; valid pixels", valid, flush=True)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boundary", type=Path, default=Path("data/administrative/country/india-soi.geojson"))
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.workers <= 12:
        parser.error("Use 1-12 download workers")
    args.output.mkdir(parents=True, exist_ok=True)
    geometry = country_geometry(args.boundary)
    support = geometry.buffer(500)
    shapely.prepare(support)
    intersection_cache = {}
    boundary_hash = soil.sha256(args.boundary)
    cache = soil.SourceCache(args.cache)
    layers = []
    for depth in soil.DEPTHS:
        for statistic in soil.STATS:
            name, root, transform = soil.load_layer(cache, depth, statistic)
            tiles = select_tiles(root, transform, support, intersection_cache)
            layers.append(dict(name=name, depth=depth, statistic=statistic, root=root, transform=transform, tiles=tiles))
            print(name, len(tiles), "source tiles", flush=True)
    plan = {"boundary": str(args.boundary), "boundary_sha256": boundary_hash,
            "layers": [{k: v for k, v in l.items() if k not in ("root", "transform")} for l in layers]}
    (args.output/"source-plan.json").write_text(json.dumps(plan, indent=2)+"\n", encoding="utf-8")
    fetch_tiles(args.cache, [p for l in layers for p in l["tiles"]], args.workers)
    if args.prepare_only:
        return
    mask = country_mask(geometry, layers[0]["transform"], native_window(geometry, layers[0]["transform"]))
    print("Country mask ready:", int(mask.sum()), "land cells", flush=True)
    outputs = [build_depth(depth, [l for l in layers if l["depth"] == depth], geometry, mask, boundary_hash,
                           args.cache, args.output) for depth in soil.DEPTHS]
    (args.output/"build-manifest.json").write_text(json.dumps({"outputs": outputs}, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
