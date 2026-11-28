#!/usr/bin/env python3
"""Verify a newer original EOG month and append it to the monthly study rasters."""

import argparse
import calendar
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio import Affine
from rasterio.windows import Window

from constituency_data import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--radiance", type=Path, required=True)
    parser.add_argument("--coverage", type=Path, required=True)
    parser.add_argument("--month", required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-directory-url", required=True)
    args = parser.parse_args()
    year, month = map(int, args.month.split("-"))
    assert year == 2026 and 1 <= month <= 12
    grid = json.loads((args.geometry / "editions.json").read_text(encoding="utf-8"))["monthly_grid"]
    transform = Affine(*grid["transform"])
    args.output.mkdir(parents=True, exist_ok=True)
    sources = []
    arrays = []
    for path in (args.radiance, args.coverage):
        assert args.month.replace("-", "") + "01-" in path.name
        assert "vcmslcfg_v10" in path.name and not path.name.endswith("crdownload")
        with rasterio.open(path) as src:
            assert src.crs.to_epsg() == 4326 and src.count == 1 and src.shape == (33601, 86401)
            assert src.scales == (1.0,) and src.offsets == (0.0,)
            col, row = ~src.transform * (transform.c, transform.f)
            window = Window(round(col), round(row), grid["width"], grid["height"])
            source_transform = src.window_transform(window)
            offsets = []
            for x, y in ((0, 0), (grid["width"], grid["height"])):
                sx, sy = source_transform * (x, y)
                cx, cy = transform * (x, y)
                offsets.append(max(abs(sx-cx)/transform.a, abs(sy-cy)/abs(transform.e)))
            # EOG and Earth Engine serialize the 15-arcsecond grid with slightly different precision.
            assert max(offsets) < 0.001, offsets
            array = src.read(1, window=window, masked=True)
            assert not np.ma.getmaskarray(array).any(), "Unexpected source nodata requires explicit treatment"
            arrays.append(array.data.astype(np.float32))
            sources.append({"file": path.name, "bytes": path.stat().st_size, "sha256": digest(path),
                            "url": args.source_directory_url.rstrip("/") + "/" + path.name,
                            "original_transform": list(src.transform)[:6], "window": list(window.flatten()),
                            "max_grid_rounding_offset_pixels": max(offsets)})
    values, cf = arrays
    assert np.isfinite(cf).all() and (cf >= 0).all() and (cf == np.floor(cf)).all()
    assert np.isfinite(values[cf > 0]).all()
    destination = args.output / f"{args.month}.tif"
    with rasterio.open(destination, "w", driver="GTiff", width=grid["width"], height=grid["height"],
                       count=2, dtype="float32", crs="EPSG:4326", transform=transform, nodata=-9999,
                       tiled=True, compress="deflate", predictor=3) as dest:
        dest.write(np.stack(arrays))
        dest.descriptions = ("avg_rad", "cf_cvg")
    with rasterio.open(destination) as result:
        for band, path in enumerate((args.radiance, args.coverage), 1):
            with rasterio.open(path) as original:
                source_window = Window(*sources[band-1]["window"])
                for _, window in result.block_windows(band):
                    reference_window = Window(source_window.col_off + window.col_off,
                                              source_window.row_off + window.row_off, window.width, window.height)
                    expected = original.read(1, window=reference_window).astype(np.float32)
                    actual = result.read(band, window=window)
                    assert np.array_equal(expected.view("uint32"), actual.view("uint32"))
    report = {"code_sha256": digest(__file__), "checked_on": "2026-11-28", "month": args.month,
              "period_start": args.month + "-01", "period_end": f"{args.month}-{calendar.monthrange(year,month)[1]}",
              "file": destination.name, "sha256": digest(destination), "bytes": destination.stat().st_size,
              "source_status": "EOG original monthly V1 vcmslcfg", "sources": sources,
              "bands": ["avg_rad", "cf_cvg"], "transform": list(transform)[:6], "shape": list(values.shape),
              "compared_pixel_pairs": values.size, "differing_pixel_bits": 0,
              "negative_observed_pixels": int(((values < 0) & (cf > 0)).sum()),
              "pixels_without_observations": int((cf <= 0).sum()),
              "grid_note": "Native pixel indices preserved without interpolation; sub-0.001-pixel coordinate serialization rounded to Earth Engine grid."}
    (args.output / f"eog-{args.month}-verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(args.month, values.size, "pixel pairs matched the original EOG files", flush=True)


if __name__ == "__main__":
    main()
