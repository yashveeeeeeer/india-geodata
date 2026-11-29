"""Package a reviewed fixed-footprint edition after all source and raster checks pass."""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil

import numpy as np
import pandas as pd

from constituency_data import ROOT, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--release-url", required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--stem", required=True)
    parser.add_argument("--builder", required=True)
    parser.add_argument("--verifier", required=True)
    args = parser.parse_args()
    evidence = args.evidence
    review = json.loads((evidence / "geometry-verification.json").read_text(encoding="utf-8"))
    assert review["geometry_review"] == "passed_research_screening"
    assert review["code_sha256"] == digest(ROOT / "scripts" / args.verifier)
    assert review["build_code_sha256"] == digest(ROOT / "scripts" / args.builder)
    assert review["provenance_sha256"] == digest(evidence / "provenance.json")
    assert review["boundary_sha256"] == digest(args.build / (args.stem + ".parquet"))
    spec = importlib.util.spec_from_file_location("package", ROOT / "scripts/package-nightlights-editions.py")
    package = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(package)
    edition = json.loads((args.build / "boundary-build.json").read_text(encoding="utf-8"))["edition"]
    eid = edition["id"]
    geometry = args.build / "geometry" / edition["prepared_file"]
    expected_hashes = {eid: digest(geometry)}
    assert expected_hashes[eid] == edition["prepared_sha256"]
    regions = pd.read_parquet(geometry, columns=["region_id"]).region_id.tolist()
    nregions = len(regions)
    assert nregions > 0 and len(set(regions)) == nregions
    manifest = json.loads((ROOT / "data/remote-sensing/nightlights-boundaries/sources.json").read_text(encoding="utf-8"))
    tables, annual_checks, audit_hashes = {}, [], {}
    for item in manifest:
        name = f"{item['series']}_{item['year']}_{item.get('satellite', '')}"
        folder = args.build / "annual" / name
        audit = json.loads((folder / "validation.json").read_text(encoding="utf-8"))
        assert audit["manifest_item"] == item and audit["boundary_sha256"] == expected_hashes
        assert audit["code_sha256"] == digest(ROOT / "scripts/build-nightlights-editions.py")
        assert audit["shared_code_sha256"] == digest(ROOT / "scripts/constituency_data.py")
        assert digest(folder / f"{eid}.parquet") == audit["panels_sha256"][eid]
        table = pd.read_parquet(folder / f"{eid}.parquet")
        package.require_table(table, ["region_id", "year", "satellite"], regions)
        assert table.year.eq(item["year"]).all() and table.series.eq(item["series"]).all()
        assert table.satellite.eq(item.get("satellite", "")).all()
        assert table.fixed_boundary_series.all() and table.verified_election_year.eq(2004).all()
        checks = audit["independent_checks"][eid]
        assert {c["region_id"] for c in checks} == set(regions)
        for check in checks:
            assert check["unexplained_differences"] == 0
            value = table.set_index("region_id").loc[check["region_id"], "sum"]
            assert np.isclose(value, check["production_sum"], rtol=1e-12, atol=1e-8, equal_nan=True)
        if item["series"] == "viirs":
            assert audit["observation_coverage"]["applied"]
            assert audit["observation_coverage"]["code_sha256"] == digest(ROOT / "scripts/mask-boundary-viirs.py")
        annual_checks.append({"series": item["series"], "year": item["year"],
                              "satellite": item.get("satellite", ""), "checks": checks})
        audit_hashes[name] = digest(folder / "validation.json")
        tables.setdefault(item["series"], []).append(table)
    assert len(annual_checks) == 115
    combined = {s: pd.concat(parts, ignore_index=True).sort_values(["region_id", "year", "satellite"])
                for s, parts in tables.items()}
    common = [c for c in pd.read_parquet(geometry).columns if c != "geometry"] + ["year"]
    args.output.mkdir(parents=True, exist_ok=True)
    files = []
    for product in ["dmsp", "viirs", "harmonized"]:
        if product == "harmonized":
            parts = []
            for series in ["dmsp_like", "viirs_like"]:
                part = combined[series].drop(columns=["series", "satellite", "period"])
                parts.append(part.rename(columns={c: series + "_" + c for c in part if c not in common}))
            table = parts[0].merge(parts[1], on=common, how="outer", validate="one_to_one").sort_values(["region_id", "year"])
            assert len(table) == 34 * nregions and table.loc[table.year.eq(2025), "dmsp_like_sum"].isna().all()
        else:
            table = combined[product]
            assert len(table) == nregions * {"dmsp": 34, "viirs": 14}[product]
        files.extend(package.write_panel(table, edition, product, args.output, args.release_url))
    monthly_dir = args.build / "monthly-panels"
    monthly = json.loads((monthly_dir / "validation.json").read_text(encoding="utf-8"))
    assert monthly["boundary_sha256"] == expected_hashes
    assert monthly["code_sha256"] == digest(ROOT / "scripts/build-viirs-partial-year.py")
    assert monthly["shared_code_sha256"] == digest(ROOT / "scripts/constituency_data.py")
    assert monthly["months"] == [f"2026-{m:02}" for m in range(1, 11)]
    assert monthly["partial_year"] and monthly["independent_temporal_checks"]["differing_values"] == 0
    monthly_checks = []
    for period, entries in monthly["independent_checks"].items():
        checks = entries[eid]
        assert {c["region_id"] for c in checks} == set(regions)
        assert all(c["unexplained_differences"] == 0 for c in checks)
        monthly_checks.append({"period": period, "checks": checks})
    assert len(monthly_checks) == 11
    for product in ["viirs-monthly-2026", "viirs-partial-2026"]:
        path = monthly_dir / f"{eid}_{product}.parquet"
        assert digest(path) == monthly["panels_sha256"][path.name]
        table = pd.read_parquet(path)
        package.require_table(table, ["region_id", "month" if "monthly" in product else "year"], regions)
        assert table.year.eq(2026).all() and table.partial_year.all()
        assert table.period_end.max() == "2026-10-31"
        assert len(table) == nregions * (10 if "monthly" in product else 1)
        files.extend(package.write_panel(table, edition, product, args.output, args.release_url))
    boundaries = []
    for path in args.build.glob(args.stem + ".*"):
        shutil.copyfile(path, args.output / path.name)
        boundaries.append({"file": path.name, "sha256": digest(path), "bytes": path.stat().st_size,
                           "format": "GeoJSON" if path.suffix == ".geojson" else "GeoParquet",
                           "url": args.release_url + "/" + path.name})
    assert len(boundaries) == 2 and len(files) == 10
    report = {"checked_on": "2026-11-29", "publication_gate": "passed_for_approximate_research_use",
              "packaging_code_sha256": digest(__file__), "geometry_review": review,
              "prepared_geometry_sha256": expected_hashes[eid], "annual_source_rasters": 115,
              "independent_annual_polygon_checks": 115 * nregions, "independent_monthly_and_partial_checks": 11 * nregions,
              "annual_audits_sha256": audit_hashes, "monthly_audit_sha256": digest(monthly_dir / "validation.json"),
              "annual_checks": annual_checks, "monthly_checks": monthly_checks,
              "monthly_temporal_check": monthly["independent_temporal_checks"],
              "csv_parquet_roundtrip": "passed", "new_geometry_regions": nregions,
              "unchanged_editions_rebuilt": 0, "boundaries": boundaries, "files": files}
    for name, obj in [("verification.json", report), ("downloads.json", files)]:
        (args.output / name).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")
    for name in ["provenance.json", "geometry-verification.json"]:
        shutil.copyfile(evidence / name, args.output / name)
    (args.output / "SHA256SUMS.txt").write_text("".join(f"{r['sha256']}  {r['file']}\n" for r in boundaries + files), encoding="utf-8")
    if (args.build / "lineage.csv").exists():
        shutil.copyfile(args.build / "lineage.csv", args.output / "lineage.csv")
    print(f"Verified {115 * nregions} annual and {11 * nregions} monthly/partial polygon checks; packaged 12 data files.")


if __name__ == "__main__":
    main()
