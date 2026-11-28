#!/usr/bin/env python3
"""Extend annual panels using checksum-verified crops from the completed build."""

import importlib.util
import json
from pathlib import Path
import sys

import rasterio

from constituency_data import ROOT, digest

spec = importlib.util.spec_from_file_location("annual", ROOT / "scripts/build-nightlights-editions.py")
annual = importlib.util.module_from_spec(spec)
spec.loader.exec_module(annual)


def verified_crop(item, build, bounds):
    name = f"{item['series']}_{item['year']}_{item.get('satellite', '')}"
    crop = build / "crops" / f"{name}.tif"
    receipt = json.loads(crop.with_suffix(".json").read_text(encoding="utf-8"))
    validation = json.loads((build / "annual" / name / "validation.json").read_text(encoding="utf-8"))
    assert receipt["manifest_item"] == item == validation["manifest_item"]
    assert receipt["bounds"] == list(bounds)
    assert receipt["code_sha256"] == validation["code_sha256"] == digest(annual.__file__)
    assert validation["shared_code_sha256"] == digest(ROOT / "scripts/constituency_data.py")
    assert receipt == validation["source"]
    assert digest(crop) == receipt["crop_sha256"]
    with rasterio.open(crop) as src:
        assert src.crs.to_epsg() == 4326 and src.count == 1
        assert list(src.shape) == receipt["shape"] and list(src.transform)[:6] == receipt["transform"]
        return src.read(1, masked=True), src.transform, receipt


def main():
    position = sys.argv.index("--verified-build")
    build = Path(sys.argv[position + 1])
    del sys.argv[position:position + 2]
    # The original extraction, masks and independent pixel checks remain unchanged.
    annual.annual_crop = lambda item, cache, output, bounds: verified_crop(item, build, bounds)
    annual.main()


if __name__ == "__main__":
    main()
