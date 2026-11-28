"""Compare new sums with published DataMeet sums without rebuilding the old panels."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from constituency_data import ROOT, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, required=True)
    parser.add_argument("--original-release", type=Path, required=True)
    parser.add_argument("--extended-release", type=Path, required=True)
    args = parser.parse_args()
    evidence = ROOT / "data/electoral/historical-review/daman-diu-2004"
    baseline = json.loads((evidence / "baseline-downloads.json").read_text(encoding="utf-8"))
    baseline = {row["file"]: row for row in baseline}
    records, inputs = [], {}
    eid = "historical-pc-daman-diu-2004"
    for product in ["dmsp", "viirs", "harmonized", "viirs-monthly-2026", "viirs-partial-2026"]:
        monthly = "2026" in product
        old_path = ((args.extended_release / f"nightlights_datameet-pc_{product}.parquet") if monthly
                    else (args.original_release / f"nightlights_pc_{product}.parquet"))
        old_hash = digest(old_path)
        assert old_hash == baseline[old_path.name]["sha256"]
        new_path = args.release / f"nightlights_{eid}_{product}.parquet"
        old = pd.read_parquet(old_path)
        old = old.loc[old.region_id.eq("pc-datameet2019:25:01")].copy()
        new = pd.read_parquet(new_path)
        assert new.region_id.nunique() == 1 and not old.empty
        keys = ["year"]
        if product == "dmsp":
            keys.append("satellite")
        if product == "viirs-monthly-2026":
            keys.append("month")
        metrics = ["dmsp_like_sum", "viirs_like_sum"] if product == "harmonized" else ["sum"]
        merged = old[keys + metrics].merge(new[keys + metrics], on=keys, suffixes=("_old", "_new"), validate="one_to_one")
        assert len(merged) == len(old) == len(new)
        for _, row in merged.iterrows():
            for metric in metrics:
                before, after = row[metric + "_old"], row[metric + "_new"]
                if pd.isna(before) and pd.isna(after):
                    continue  # Li has no 2025 raster.
                assert np.isfinite(before) and np.isfinite(after)
                records.append({"product": product, "metric": metric, **{key: row[key] for key in keys},
                                "datameet_sum": before, "research_extent_sum": after,
                                "difference": after - before,
                                "difference_percent_of_datameet": (after-before)/before*100 if before else None})
        inputs[old_path.name] = {"sha256": old_hash, "url": baseline[old_path.name]["url"]}
        inputs[new_path.name] = {"sha256": digest(new_path)}
    table = pd.DataFrame(records)
    assert len(table) == 126
    output = args.release / "footprint-sensitivity.csv"
    table.to_csv(output, index=False, lineterminator="\n")
    ranges = []
    for (product, metric), group in table.groupby(["product", "metric"]):
        values = group.difference_percent_of_datameet.dropna()
        ranges.append({"product": product, "metric": metric, "rows": len(group),
                       "minimum_percent": float(values.min()), "maximum_percent": float(values.max())})
    report = {"checked_on": "2026-11-29", "code_sha256": digest(__file__),
              "inputs": inputs, "rows": len(table), "csv_sha256": digest(output), "ranges": ranges,
              "interpretation": "Same source scales and years, different fixed footprints. Differences include tidal/water coverage and detached components, not temporal change or a test of sensor accuracy.",
              "old_regions_recomputed": 0}
    (args.release / "footprint-sensitivity.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(ranges))


if __name__ == "__main__":
    main()
