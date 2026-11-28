#!/usr/bin/env python3
"""Explain differences from the earlier district panel using the same source rasters."""

import argparse
import json
from pathlib import Path
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask, rasterize

from constituency_data import ROOT, digest, integer_window, polygonal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/ntl")
    args = parser.parse_args()
    old_path = ROOT / "data/remote-sensing/nightlights-dmsp-viirs/nightlights_dmsp_viirs_district_panel.csv"
    old = pd.read_csv(old_path)
    new = pd.read_parquet(args.panel).rename(columns={"source_id": "district_id"})
    new.district_id = new.district_id.astype(int)
    joined = new.merge(old, on=["district_id", "year"], suffixes=("_new", "_old"), validate="one_to_one")
    other = joined.district_id != 104
    for col in ("dmsp_like_sum", "dmsp_like_sum_gt7"):
        assert np.allclose(joined.loc[other, col+"_new"], joined.loc[other, col+"_old"], rtol=0, atol=0, equal_nan=True)
    delta = (joined.loc[other, "viirs_like_sum_new"] - joined.loc[other, "viirs_like_sum_old"]).abs()
    assert (delta <= 0.00500001).all(), "Difference is larger than earlier two-decimal rounding"
    districts = gpd.read_file(ROOT / "data/administrative/districts/census-2011/2011_Dist.shp").to_crs(4326).sort_values("censuscode").reset_index(drop=True)
    position = districts.index[districts.censuscode.astype(int) == 104].item()
    raw = districts.geometry.iloc[position]
    repaired = polygonal(raw)
    assert repaired.is_valid
    checks = []
    li = args.cache / "li2020/Harmonized_DN_NTL_2004_calDMSP.tif"
    chen = args.cache / "chen-v2/2004_Version2.zip"
    with zipfile.ZipFile(chen) as archive:
        inner = next(n for n in archive.namelist() if n.endswith(".tif"))
    for series, path in [("dmsp_like", str(li)), ("viirs_like", "/vsizip/" + chen.resolve().as_posix() + "/" + inner)]:
        with rasterio.open(path) as src:
            window = integer_window(repaired.bounds, src.transform, src.width, src.height)
            transform = src.window_transform(window)
            values = src.read(1, window=window, masked=True)
        valid = ~np.ma.getmaskarray(values) & np.isfinite(values.data) & (values.data >= 0)
        labels = rasterize(((g, i+1) for i, g in enumerate(districts.geometry)),
                           out_shape=values.shape, transform=transform, fill=0, dtype="int32")
        old_mask = labels == position+1
        raw_mask = geometry_mask([raw], values.shape, transform, invert=True)
        fixed_mask = geometry_mask([repaired], values.shape, transform, invert=True)
        sums = {name: float(values.data[mask & valid].astype(np.float64).sum())
                for name, mask in [("old_label_grid", old_mask), ("raw_single_polygon", raw_mask), ("repaired_polygon", fixed_mask)]}
        row = joined.loc[(joined.district_id == 104) & (joined.year == 2004)].iloc[0]
        tolerance = 0 if series == "dmsp_like" else 0.00500001
        assert abs(sums["old_label_grid"] - row[series+"_sum_old"]) <= tolerance
        assert np.isclose(sums["repaired_polygon"], row[series+"_sum_new"], atol=1e-8, rtol=1e-12)
        checks.append({"series": series, "year": 2004, "district_id": 104, "sums": sums,
                       "source_polygon_valid": bool(raw.is_valid),
                       "pixels_changed_by_repair": int(np.count_nonzero(raw_mask != fixed_mask)),
                       "pixels_lost_to_other_labels": int(np.count_nonzero(raw_mask & ~old_mask)),
                       "new_panel_sum": float(row[series+"_sum_new"]), "old_panel_sum": float(row[series+"_sum_old"])})
    report = {"other_district_li_sums_unchanged": True,
              "other_district_chen_max_absolute_change": float(delta.max()),
              "other_district_chen_changes_within_old_rounding": True,
              "alwar_checks": checks, "input_sha256": {old_path.name: digest(old_path), args.panel.name: digest(args.panel), li.name: digest(li), chen.name: digest(chen)},
              "code_sha256": digest(__file__)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
