#!/usr/bin/env python3
"""Require complete verified editions and months before creating public download records."""

import argparse
import importlib.util
import json
from pathlib import Path
import shutil

import numpy as np
import pandas as pd

from constituency_data import ROOT, digest


def require_table(table, keys, regions):
    assert not table.duplicated(keys).any()
    assert set(table.region_id) == set(regions)
    assert (table.valid_pixels.between(0, table.grid_pixels)).all()
    observed = table.valid_pixels > 0
    assert np.isfinite(table.loc[observed, ["sum", "mean", "max"]]).all().all()
    assert table.loc[~observed, ["sum", "mean", "max"]].isna().all().all()
    assert np.allclose(table.loc[observed, "sum"], table.loc[observed, "mean"] * table.loc[observed, "valid_pixels"], rtol=1e-12, atol=1e-7)
    assert (table.loc[observed, "mean"] <= table.loc[observed, "max"] + 1e-9).all()
    excluded = table.status.str.startswith("excluded")
    assert (table.loc[excluded, "valid_pixels"] == 0).all()
    assert table.loc[excluded, ["sum", "mean", "max"]].isna().all().all()
    table["valid_share"] = table.valid_pixels.div(table.grid_pixels.replace(0, np.nan))


def write_panel(table, edition, product, output, release_url):
    records = []
    for extension in ("csv", "parquet"):
        path = output / f"nightlights_{edition['id']}_{product}.{extension}"
        if extension == "csv":
            table.to_csv(path, index=False)
            reread = pd.read_csv(path, dtype={"source_id": str}, keep_default_na=False, na_values=[""])
        else:
            table.to_parquet(path, index=False)
            reread = pd.read_parquet(path)
        assert table.columns.tolist() == reread.columns.tolist() and len(table) == len(reread)
        for col in table.select_dtypes(include="number"):
            assert np.allclose(table[col], reread[col], rtol=1e-12, atol=1e-8, equal_nan=True), (path, col)
        for col in ("region_id", "boundary_edition", "status"):
            assert table[col].tolist() == reread[col].tolist(), (path, col)
        record = {"geography": {"AC": "ac", "PC": "pc", "District": "district"}[edition["level"]],
                  "boundary_edition": edition["id"], "product": product, "file": path.name,
                  "bytes": path.stat().st_size, "sha256": digest(path), "rows": len(table),
                  "years": [int(table.year.min()), int(table.year.max())], "url": release_url + "/" + path.name}
        if product.startswith("viirs-"):
            record.update(partial_year=True, period_start=table.period_start.min(), period_end=table.period_end.max())
        records.append(record)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--original-release", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--release-url", required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    geometry = args.build / "geometry"
    registry = json.loads((geometry / "editions.json").read_text(encoding="utf-8"))
    assert registry["code_sha256"] == digest(ROOT / "scripts/prepare-nightlights-editions.py")
    assert registry["published_boundary_index_sha256"] == digest(ROOT / "docs/electoral/editions.json")
    editions = [e for e in registry["editions"] if e["available"]]
    new = [e for e in editions if not e.get("reuse_original_level")]
    hashes = {e["id"]: digest(geometry / e["prepared_file"]) for e in editions}
    assert hashes == {e["id"]: e["prepared_sha256"] for e in editions}
    historical = json.loads((args.build / "historical-pc-geometry-check.json").read_text())
    assert historical["code_sha256"] == digest(ROOT / "scripts/verify-historical-pc-nightlights.py")
    assert historical["assembly_geometry_sha256"] == hashes["pre2008-ac"]
    assert historical["membership_sha256"] == digest(ROOT / "data/electoral/results/historical-pc-membership.csv")
    assert historical["parliamentary_source_sha256"] == next(e for e in editions if e["id"] == "pre2008-pc-reconstructed")["input"]["sha256"]
    assert historical["constituencies_checked"] == 338 and historical["assembly_members_checked"] == 2584
    assert historical["maximum_symmetric_difference_square_degrees"] <= 1e-10
    shutil.copyfile(args.build / "historical-pc-geometry-check.json", args.output / "historical-pc-geometry-check.json")
    regions = {e["id"]: pd.read_parquet(geometry / e["prepared_file"], columns=["region_id"]).region_id.tolist() for e in editions}
    for edition in editions:
        table_editions = pd.read_parquet(geometry / edition["prepared_file"], columns=["boundary_edition"]).boundary_edition.unique()
        assert len(table_editions) == 1
        edition["table_boundary_edition"] = table_editions[0]
    manifest = json.loads((ROOT / "data/remote-sensing/nightlights-boundaries/sources.json").read_text())
    annual, tables, files = [], {}, []
    expected = {e["id"]: hashes[e["id"]] for e in new}
    for item in manifest:
        name = f"{item['series']}_{item['year']}_{item.get('satellite', '')}"
        folder = args.build / "annual" / name
        audit = json.loads((folder / "validation.json").read_text())
        assert audit["manifest_item"] == item and audit["boundary_sha256"] == expected
        assert audit["code_sha256"] == digest(ROOT / "scripts/build-nightlights-editions.py")
        assert audit["shared_code_sha256"] == digest(ROOT / "scripts/constituency_data.py")
        if "merged_batches" in audit:
            assert audit["merged_batches"]["code_sha256"] == digest(ROOT / "scripts/merge-nightlights-edition-build.py")
        if item["series"] == "viirs":
            assert audit["observation_coverage"]["applied"]
            assert audit["observation_coverage"]["code_sha256"] == digest(ROOT / "scripts/mask-boundary-viirs.py")
        for eid in expected:
            path = folder / f"{eid}.parquet"
            assert digest(path) == audit["panels_sha256"][eid]
            table = pd.read_parquet(path)
            require_table(table, ["region_id", "year", "satellite"], regions[eid])
            assert table.year.eq(item["year"]).all() and table.series.eq(item["series"]).all()
            assert table.satellite.eq(item.get("satellite", "")).all()
            assert len(table) == len(regions[eid])
            sums = table.set_index("region_id")["sum"]
            assert audit["independent_checks"][eid], "No independent region checks"
            for check in audit["independent_checks"][eid]:
                assert check["unexplained_differences"] == 0
                if pd.notna(sums[check["region_id"]]):
                    assert np.isclose(sums[check["region_id"]], check["production_sum"], rtol=1e-12, atol=1e-8)
            tables.setdefault((eid, item["series"]), []).append(table)
        annual.append(audit)
    common = ["region_id", "source_id", "region_name", "state_name", "boundary_edition", "geometry_repaired",
              "status", "source_feature_count", "area_km2", "year"]
    for edition in new:
        eid = edition["id"]
        combined = {s: pd.concat(tables[(eid, s)], ignore_index=True).sort_values(["region_id", "year", "satellite"])
                    for s in ("dmsp_like", "viirs_like", "dmsp", "viirs")}
        for s, table in combined.items():
            expected_items = [i for i in manifest if i["series"] == s]
            assert len(table) == len(regions[eid]) * len(expected_items)
            require_table(table, ["region_id", "year", "satellite"], regions[eid])
        for product in ("dmsp", "viirs", "harmonized"):
            if product == "harmonized":
                parts = []
                for s in ("dmsp_like", "viirs_like"):
                    table = combined[s].drop(columns=["series", "satellite", "period"])
                    parts.append(table.rename(columns={c: s + "_" + c for c in table.columns if c not in common}))
                table = parts[0].merge(parts[1], on=common, how="outer", validate="one_to_one").sort_values(["region_id", "year"])
                assert len(table) == len(regions[eid])*34
                assert table.loc[table.year == 2025, "dmsp_like_sum"].isna().all()
            else:
                table = combined[product]
            files.extend(write_panel(table, edition, product, args.output, args.release_url))
    monthly_folder = args.build / "monthly-panels"
    monthly = json.loads((monthly_folder / "validation.json").read_text())
    assert monthly["code_sha256"] == digest(ROOT / "scripts/build-viirs-partial-year.py")
    if "merged_batches" in monthly:
        assert monthly["merged_batches"]["code_sha256"] == digest(ROOT / "scripts/merge-nightlights-edition-build.py")
    assert monthly["boundary_sha256"] == hashes and monthly["partial_year"] is True
    assert monthly["months"] == [f"2026-{i:02d}" for i in range(1, len(monthly["months"])+1)]
    assert monthly["months"][-1] == "2026-10", "This release must include October, the latest verified EOG month"
    assert monthly["independent_temporal_checks"]["differing_values"] == 0
    assert all(c["unexplained_differences"] == 0 for checks in monthly["independent_checks"].values()
               for group in checks.values() for c in group)
    for edition in editions:
        eid = edition["id"]
        for product in ("viirs-monthly-2026", "viirs-partial-2026"):
            path = monthly_folder / f"{eid}_{product}.parquet"
            assert digest(path) == monthly["panels_sha256"][path.name]
            table = pd.read_parquet(path)
            keys = ["region_id", "month"] if "monthly" in product else ["region_id", "year"]
            require_table(table, keys, regions[eid])
            assert table.year.eq(2026).all() and table.partial_year.all()
            assert table.period_end.max() == "2026-10-31"
            if "monthly" in product:
                assert sorted(table.month.unique()) == monthly["months"]
                assert len(table) == len(regions[eid])*len(monthly["months"])
            else:
                assert len(table) == len(regions[eid]) and table.months_count.eq(len(monthly["months"])).all()
                assert (table.pixels_with_all_months <= table.valid_pixels).all()
            files.extend(write_panel(table, edition, product, args.output, args.release_url))
    reused = json.loads((args.original_release / "downloads.json").read_text())
    shutil.copyfile(args.original_release / "downloads.json", args.output / "original-downloads.json")
    old_editions = {"ac": "susewind-ac", "pc": "datameet-pc", "district": "district-census2011"}
    for record in reused:
        assert digest(args.original_release / record["file"]) == record["sha256"]
        record["boundary_edition"] = old_editions[record["geography"]]
    all_files = reused + files
    assert len(all_files) == len(editions)*5*2
    choices = [(r["boundary_edition"], r["product"], r["file"].split(".")[-1]) for r in all_files]
    assert len(choices) == len(set(choices))
    summary = {"checked_on": "2026-11-29", "source_availability_checked_on": "2026-11-28", "packaging_code_sha256": digest(__file__),
               "available_geographies": len(editions), "unavailable_editions": [e["id"] for e in registry["editions"] if not e["available"]],
               "new_annual_editions": len(new), "annual_source_rasters": len(annual),
               "historical_pc_polygons_independently_checked": historical["constituencies_checked"],
               "current_ac_polygons_independently_checked": sum(e.get("published_geometry_comparison", {}).get("regions_checked", 0) for e in editions),
               "months": monthly["months"], "partial_year": True, "period_end": "2026-10-31",
               "new_data_files": len(files), "reused_data_files": len(reused), "total_data_files": len(all_files),
               "independent_region_year_checks": sum(len(c) for a in annual for c in a["independent_checks"].values()),
               "independent_region_month_checks": sum(len(c) for a in monthly["independent_checks"].values() for c in a.values()),
               "csv_parquet_roundtrips": "passed", "publication_gate": "passed"}
    for filename, payload in (("downloads.json", all_files), ("extension-downloads.json", files),
                              ("boundary-editions.json", registry), ("extension-validation.json", summary),
                              ("extension-annual-validation.json", annual), ("monthly-validation.json", monthly)):
        (args.output / filename).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (args.output / "SHA256SUMS.txt").write_text("".join(f"{f['sha256']}  {f['file']}\n" for f in all_files), encoding="utf-8")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
