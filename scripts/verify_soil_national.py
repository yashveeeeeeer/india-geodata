#!/usr/bin/env python3
"""Independently compare the published India rasters with original SoilGrids tiles."""

import argparse
import json
import time
import xml.etree.ElementTree as ET
from contextlib import ExitStack
from pathlib import Path

import numpy as np
import rasterio
import rasterio.features
import shapely
from affine import Affine
from pyproj import Transformer
from rasterio.windows import Window
from shapely.ops import transform as project

import soil_bulk_density as soil


POINTS = [
    ("north", 77, 28), ("south", 78, 10), ("west", 70.5, 23),
    ("central", 80, 23), ("east", 86, 21), ("northeast", 93, 26),
    ("kashmir", 74.85, 34.1), ("kavaratti", 72.64, 10.56),
    ("andaman", 92.75, 12), ("great-nicobar", 93.85, 6.9),
    ("source-masked-land", 78, 34), ("ocean", 75, 10),
]


def reference_geometry(path):
    document = json.loads(path.read_text(encoding="utf-8"))
    shapes = [shapely.from_geojson(json.dumps(f["geometry"])) for f in document["features"]]
    geographic = shapely.union_all(shapes)
    assert geographic.is_valid
    transform = Transformer.from_crs(4326, soil.SOURCE_CRS, always_xy=True)
    return project(transform.transform, shapely.segmentize(geographic, 0.01))


def reference_vrt(original, cache_dir, output, geometry, verified):
    root = ET.parse(original).getroot()
    transform = Affine.from_gdal(*map(float, root.findtext("GeoTransform").split(",")))
    band = root.find("VRTRasterBand")
    kept = 0
    for source in list(band):
        if source.tag == "Overview":
            band.remove(source)
        elif source.tag in ("SimpleSource", "ComplexSource"):
            node = source.find("SourceFilename")
            path = cache_dir / node.text.removeprefix("./")
            if not path.exists():
                rect = source.find("DstRect").attrib
                x, y, w, h = [float(rect[k]) for k in ("xOff", "yOff", "xSize", "ySize")]
                left, top = transform * (x, y)
                right, bottom = transform * (x+w, y+h)
                assert not geometry.intersects(shapely.box(left, bottom, right, top)), f"Missing land tile: {path}"
                band.remove(source)
                continue
            if path not in verified:
                receipt = json.loads(path.with_name(path.name+".source.json").read_text(encoding="utf-8"))
                assert soil.sha256(path) == receipt["sha256"], f"Source hash: {path}"
                verified.add(path)
            node.text = path.resolve().as_posix()
            node.set("relativeToVRT", "0")
            kept += 1
    destination = output / original.name
    ET.ElementTree(root).write(destination, encoding="utf-8", xml_declaration=True)
    return destination, transform, kept


def verify(output, cache_dir, boundary, report_path, wait_for_build=False):
    geometry = reference_geometry(boundary)
    shapely.prepare(geometry)
    work = output / "verification-work"
    work.mkdir(exist_ok=True)
    checked, files = set(), []
    mask = None
    common_transform = None
    wcs_checks = json.loads((Path(__file__).resolve().parents[1] / "data/environment/soil-bulk-density/validation.json").read_text(encoding="utf-8"))["checks"]
    for depth in soil.DEPTHS:
        path = output / f"india-bulk-density-{depth}.tif"
        deadline = time.monotonic() + 1800
        while wait_for_build and not path.with_suffix(".json").exists():
            if time.monotonic() > deadline:
                raise TimeoutError(f"Build receipt did not arrive: {path.name}")
            time.sleep(5)
        receipt = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        assert receipt["boundary_sha256"] == soil.sha256(boundary)
        assert receipt["sha256"] == soil.sha256(path)
        reference_paths = []
        for statistic, suffix in soil.STATS.items():
            original = cache_dir / f"bdod_{depth}_{suffix}.vrt"
            source_receipt = json.loads(original.with_name(original.name+".source.json").read_text(encoding="utf-8"))
            assert soil.sha256(original) == source_receipt["sha256"]
            reference_paths.append(reference_vrt(original, cache_dir, work, geometry, checked))
        valid = np.zeros(4, dtype="int64")
        ranges = [[32767, -32768] for _ in range(4)]
        quantile_violations = 0
        checked_values = 0
        with ExitStack() as stack:
            dst = stack.enter_context(rasterio.open(path))
            refs = [stack.enter_context(rasterio.open(p[0])) for p in reference_paths]
            assert dst.count == 4 and dst.descriptions == tuple(soil.STATS)
            assert dst.res == (250, 250) and dst.nodata == -32768
            assert dst.dtypes == ("int16",)*4
            # GeoTIFF serializes omitted zero projection parameters explicitly.
            # Compare the normalized mathematical definition, not WKT text names.
            assert dst.crs.to_dict() == refs[0].crs.to_dict()
            assert rasterio.crs.CRS.from_string(dst.crs.to_proj4()) == rasterio.crs.CRS.from_string(soil.SOURCE_CRS)
            assert dst.tags(ns="IMAGE_STRUCTURE").get("LAYOUT") == "COG"
            assert list(dst.shape) == receipt["shape"]
            assert all(ref.transform == refs[0].transform for ref in refs)
            col0, row0 = ~refs[0].transform * (dst.transform.c, dst.transform.f)
            assert col0 == round(col0) and row0 == round(row0)
            if mask is None:
                common_transform = dst.transform
                mask = rasterio.features.geometry_mask([geometry], dst.shape, dst.transform, invert=True)
                # A different point-in-polygon implementation checks raster masking.
                rng = np.random.default_rng(20261129)
                rr = rng.integers(0, dst.height, 50000)
                cc = rng.integers(0, dst.width, 50000)
                xx, yy = dst.transform * (cc+0.5, rr+0.5)
                assert np.array_equal(mask[rr, cc], shapely.contains_xy(geometry, xx, yy))
            assert dst.transform == common_transform and dst.shape == mask.shape
            assert int(mask.sum()) == receipt["inside_outline_pixels"]
            for _, block in dst.block_windows(1):
                r, c, h, w = map(int, (block.row_off, block.col_off, block.height, block.width))
                inside = mask[r:r+h, c:c+w]
                actual = dst.read(window=block)
                assert np.all(actual[:, ~inside] == -32768), "Unmasked outside-country values"
                source_window = Window(col0+c, row0+r, w, h)
                for i, ref in enumerate(refs):
                    expected = ref.read(1, window=source_window) if inside.any() else np.full((h, w), -32768, dtype="int16")
                    expected[~inside] = -32768
                    assert np.array_equal(actual[i], expected), f"Changed source pixels: {depth}, band {i+1}, {block}"
                    values = actual[i][actual[i] != -32768]
                    valid[i] += values.size
                    if values.size:
                        ranges[i][0] = min(ranges[i][0], int(values.min()))
                        ranges[i][1] = max(ranges[i][1], int(values.max()))
                    checked_values += h*w
                qvalid = np.all(actual[1:] != -32768, axis=0)
                quantile_violations += int(np.count_nonzero(qvalid & ((actual[2] > actual[1]) | (actual[1] > actual[3]))))
            assert valid.tolist() == receipt["valid_pixels"]
            assert ranges == receipt["value_ranges_cg_cm3"]
            assert quantile_violations == 0, "Source quantile crossing requires review"
            assert all(v[0] > 0 and v[1] < 300 for v in ranges), "Density range requires review"
            samples = []
            for label, lon, lat in POINTS:
                x, y = soil.TO_NATIVE.transform(lon, lat)
                row, col = dst.index(x, y)
                in_grid = 0 <= row < dst.height and 0 <= col < dst.width
                in_outline = bool(mask[row, col]) if in_grid else False
                values = next(dst.sample([(x, y)])).tolist()
                source_values = [int(next(ref.sample([(x, y)]))[0]) for ref in refs]
                assert values == (source_values if in_outline else [-32768]*4)
                if label in ("kavaratti", "great-nicobar"):
                    assert in_outline, f"Missing island group: {label}"
                samples.append(dict(place=label, longitude=lon, latitude=lat, inside_outline=in_outline,
                                    raster_values_cg_cm3=values, original_values_cg_cm3=source_values))
            benchmarks = 0
            for check in wcs_checks:
                if not check["layer"].startswith(f"bdod_{depth}_"):
                    continue
                suffix = check["layer"].removeprefix(f"bdod_{depth}_")
                band = list(soil.STATS.values()).index(suffix)
                xy = soil.TO_NATIVE.transform(check["longitude"], check["latitude"])
                expected = check["webdav_raw_value"]
                assert int(next(dst.sample([xy]))[band]) == (-32768 if expected is None else expected)
                benchmarks += 1
            files.append(dict(file=path.name, sha256=receipt["sha256"], bytes=path.stat().st_size,
                              shape=list(dst.shape), bands=list(dst.descriptions),
                              valid_pixels=valid.tolist(), value_ranges_cg_cm3=ranges,
                              compared_pixel_values=checked_values, quantile_violations=quantile_violations,
                              samples=samples, earlier_wcs_benchmark_checks=benchmarks, passed=True))
        print("Verified", path.name, "all", checked_values, "pixel values", flush=True)
    report = dict(passed=True, checked_on="2026-11-29", source_tiles_hash_checked=len(checked),
                  boundary_sha256=soil.sha256(boundary), mask_point_checks=50000,
                  checks=["Every output cell equals original VRT value or outside-outline nodata",
                          "All original source tiles intersecting land are present",
                          "Source and output SHA-256, native grid, CRS, band order, COG layout",
                          "Source nodata preserved, quantile order, density ranges",
                          "Independent point-in-polygon mask checks and island samples"],
                  limitation="Verifies extraction fidelity, not the predictive accuracy of the underlying soil model.",
                  files=files)
    report_path.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--boundary", type=Path, default=Path("data/administrative/country/india-soi.geojson"))
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--wait-for-build", action="store_true", help="Check each depth as soon as its completed build receipt is available")
    args = parser.parse_args()
    verify(args.output, args.cache, args.boundary, args.report, args.wait_for_build)


if __name__ == "__main__":
    main()
