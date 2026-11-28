#!/usr/bin/env python3
"""Verify, expand shared geometry statistics and package only new historical panels."""

import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

from constituency_data import ROOT, digest

spec = importlib.util.spec_from_file_location("pack", ROOT / "scripts/package-nightlights-editions.py")
pack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pack)

GEOMETRY_COLUMNS = ["region_id", "source_id", "region_name", "state_name", "boundary_edition", "geometry_repaired",
                    "status", "source_feature_count", "area_km2"]


def expand(table, regions, mapping):
    linked = mapping[mapping.region_id.isin(regions.region_id)]
    assert len(linked) == len(regions) and linked.region_id.is_unique
    data = table.drop(columns=[c for c in GEOMETRY_COLUMNS if c != "region_id"]).rename(columns={"region_id": "geometry_id"})
    result = linked.merge(data, on="geometry_id", how="left", validate="many_to_many")
    assert len(result) == len(regions) * (len(table) // table.region_id.nunique())
    result = regions.merge(result.drop(columns="geometry_id"), on="region_id", validate="one_to_many")
    eid = regions.boundary_edition.iloc[0]
    first, last = (1977, 1999) if eid.startswith("pre2000") else (2001, 2008)
    result["boundary_first_election_year"], result["boundary_last_election_year"] = first, last
    result["fixed_boundary_series"] = True
    return result


def check_samples(audit, table, eid):
    sums = table.set_index("region_id")["sum"]
    assert audit[eid]
    for check in audit[eid]:
        assert check["unexplained_differences"] == 0
        actual = sums[check["region_id"]]
        assert np.isnan(actual) or np.isclose(actual, check["production_sum"], rtol=1e-12, atol=1e-8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--baseline-downloads", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--release-url", required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    geometry = args.build / "geometry"
    receipt = json.loads((geometry / "geometry-validation.json").read_text(encoding="utf-8"))
    assert receipt["code_sha256"] == digest(ROOT / "scripts/prepare-historical-nightlights.py")
    assert receipt["constituencies_checked"] == 348
    assert all(x["symmetric_difference_square_degrees"] <= 1e-12 for x in receipt["checks"])
    editions = json.loads((geometry / "output-editions.json").read_text(encoding="utf-8"))["editions"]
    registry = json.loads((geometry / "editions.json").read_text(encoding="utf-8"))
    unique = next(e for e in registry["editions"] if e["id"] == "historical-unique")
    eid = unique["id"]
    assert digest(geometry / unique["prepared_file"]) == unique["prepared_sha256"]
    regions = pd.read_parquet(geometry / unique["prepared_file"]).drop(columns="geometry")
    mapping = pd.DataFrame(json.loads((geometry / "reuse-mapping.json").read_text(encoding="utf-8")))
    assert set(mapping.geometry_id) == set(regions.region_id) and len(mapping) == 348 and mapping.region_id.is_unique
    expected = {eid: unique["prepared_sha256"]}
    manifest = json.loads((ROOT / "data/remote-sensing/nightlights-boundaries/sources.json").read_text(encoding="utf-8"))
    annual, tables = [], {}
    for item in manifest:
        name = f"{item['series']}_{item['year']}_{item.get('satellite', '')}"
        folder = args.build / "annual" / name
        audit = json.loads((folder / "validation.json").read_text(encoding="utf-8"))
        assert audit["manifest_item"] == item and audit["boundary_sha256"] == expected
        assert audit["code_sha256"] == digest(ROOT / "scripts/build-nightlights-editions.py")
        assert audit["shared_code_sha256"] == digest(ROOT / "scripts/constituency_data.py")
        path = folder / f"{eid}.parquet"
        assert digest(path) == audit["panels_sha256"][eid]
        table = pd.read_parquet(path)
        pack.require_table(table, ["region_id", "year", "satellite"], regions.region_id)
        assert len(table) == len(regions) and table.year.eq(item["year"]).all() and table.series.eq(item["series"]).all()
        assert table.satellite.eq(item.get("satellite", "")).all()
        if item["series"] == "viirs":
            assert audit["observation_coverage"]["applied"]
            assert audit["observation_coverage"]["code_sha256"] == digest(ROOT / "scripts/mask-boundary-viirs.py")
            assert (table.valid_pixels <= table.grid_pixels - table.pixels_without_observations).all()
        check_samples(audit["independent_checks"], table, eid)
        tables.setdefault(item["series"], []).append(table)
        annual.append(audit)
    combined = {key: pd.concat(value, ignore_index=True).sort_values(["region_id", "year", "satellite"])
                for key, value in tables.items()}
    monthly = json.loads((args.build / "monthly-panels/validation.json").read_text(encoding="utf-8"))
    assert monthly["boundary_sha256"] == expected
    assert monthly["code_sha256"] == digest(ROOT / "scripts/build-viirs-partial-year.py")
    assert monthly["shared_code_sha256"] == digest(ROOT / "scripts/constituency_data.py")
    assert monthly["months"] == [f"2026-{m:02d}" for m in range(1, 11)]
    assert monthly["independent_temporal_checks"]["differing_values"] == 0
    monthly_tables = {}
    for product in ("viirs-monthly-2026", "viirs-partial-2026"):
        path = args.build / "monthly-panels" / f"{eid}_{product}.parquet"
        assert digest(path) == monthly["panels_sha256"][path.name]
        table = pd.read_parquet(path)
        pack.require_table(table, ["region_id", "month" if product == "viirs-monthly-2026" else "year"], regions.region_id)
        assert table.partial_year.all() and table.period_end.max() == "2026-10-31"
        if product == "viirs-monthly-2026":
            assert len(table) == len(regions) * 10
            for month, group in table.groupby("month"):
                check_samples(monthly["independent_checks"][month], group, eid)
        else:
            assert len(table) == len(regions) and table.months_count.eq(10).all()
            check_samples(monthly["independent_checks"]["partial-year"], table, eid)
        monthly_tables[product] = table
    files = []
    common = GEOMETRY_COLUMNS + ["year", "boundary_first_election_year", "boundary_last_election_year", "fixed_boundary_series"]
    for edition in editions:
        path = geometry / edition["prepared_file"]
        assert digest(path) == edition["prepared_sha256"]
        target = pd.read_parquet(path).drop(columns="geometry")
        expanded = {series: expand(table, target, mapping) for series, table in combined.items()}
        for series, table in expanded.items():
            assert len(table) == 174 * sum(i["series"] == series for i in manifest)
            pack.require_table(table, ["region_id", "year", "satellite"], target.region_id)
        for product in ("dmsp", "viirs", "harmonized"):
            if product == "harmonized":
                parts = []
                for series in ("dmsp_like", "viirs_like"):
                    table = expanded[series].drop(columns=["series", "satellite", "period"])
                    parts.append(table.rename(columns={c: series + "_" + c for c in table if c not in common}))
                table = parts[0].merge(parts[1], on=common, how="outer", validate="one_to_one")
                assert len(table) == 174 * 34
                assert table.loc[table.year.eq(2025), "dmsp_like_sum"].isna().all()
            else:
                table = expanded[product]
            files += pack.write_panel(table.sort_values(["region_id", "year"]), edition, product, args.output, args.release_url)
        for product, table in monthly_tables.items():
            files += pack.write_panel(expand(table, target, mapping), edition, product, args.output, args.release_url)
    old = json.loads(args.baseline_downloads.read_text(encoding="utf-8"))
    assert not {f["boundary_edition"] for f in old}.intersection(e["id"] for e in editions)
    downloads = old + files
    assert len({(r["boundary_edition"], r["product"], r["file"].split(".")[-1]) for r in downloads}) == len(downloads)
    assert downloads[:len(old)] == old
    summary = {"checked_on": "2026-11-29", "publication_gate": "passed", "packaging_code_sha256": digest(__file__),
               "crop_reuse_code_sha256": digest(ROOT / "scripts/build-historical-nightlights.py"),
               "boundary_checks": receipt["constituencies_checked"], "distinct_geometries": receipt["distinct_geometries"],
               "identical_geometry_reuses": receipt["identical_geometry_reuses"], "reused_download_records": len(old),
               "baseline_downloads_sha256": digest(args.baseline_downloads), "new_data_files": len(files),
               "annual_source_rasters": len(annual), "months": monthly["months"], "partial_year": True,
               "independent_region_year_checks": sum(len(a["independent_checks"][eid]) for a in annual),
               "independent_region_month_checks": sum(len(a[eid]) for a in monthly["independent_checks"].values()),
               "csv_parquet_roundtrips": "passed"}
    for name, value in (("downloads.json", downloads), ("historical-downloads.json", files),
                        ("historical-validation.json", summary), ("historical-geometry-validation.json", receipt),
                        ("historical-annual-validation.json", annual), ("historical-monthly-validation.json", monthly),
                        ("historical-reuse-mapping.json", mapping.to_dict("records")), ("historical-editions.json", {"editions": editions})):
        (args.output / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    (args.output / "SHA256SUMS.txt").write_text("".join(f"{f['sha256']}  {f['file']}\n" for f in files), encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
