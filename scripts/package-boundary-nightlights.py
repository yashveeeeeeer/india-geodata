#!/usr/bin/env python3
"""Check completed annual aggregates and package real CSV/Parquet panels."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from constituency_data import ROOT, digest


def check(table, keys):
    assert not table.duplicated(keys).any(), f"Duplicate keys: {keys}"
    assert (table.valid_pixels <= table.grid_pixels).all()
    assert (table.valid_pixels >= 0).all()
    nonempty = table.valid_pixels > 0
    assert table.loc[nonempty, ["sum", "mean", "max"]].notna().all().all()
    assert table.loc[~nonempty, ["sum", "mean", "max"]].isna().all().all()
    assert np.allclose(table.loc[nonempty, "sum"], table.loc[nonempty, "mean"] * table.loc[nonempty, "valid_pixels"], rtol=1e-12, atol=1e-7)
    assert (table.loc[nonempty, "mean"] <= table.loc[nonempty, "max"] + 1e-9).all()
    table["valid_share"] = table.valid_pixels.div(table.grid_pixels.replace(0, np.nan))
    return {"rows": len(table), "regions": table.region_id.nunique(), "years": sorted(table.year.unique().tolist()),
            "empty_rows": int((~nonempty).sum()),
            "excluded_rows": int(table.status.str.startswith("excluded").sum())}


def benchmark_districts(new):
    path = ROOT / "data/remote-sensing/nightlights-dmsp-viirs/nightlights_dmsp_viirs_district_panel.csv"
    old = pd.read_csv(path)
    new = new.copy()
    new["district_id"] = new.source_id.astype(int)
    merged = new.merge(old, on=["district_id", "year"], suffixes=("_new", "_old"), validate="one_to_one")
    report = {"comparison_file_sha256": digest(path), "matched_rows": len(merged), "metrics": {}}
    for metric in ("dmsp_like_sum", "dmsp_like_sum_gt7", "viirs_like_sum"):
        a, b = merged[metric + "_new"], merged[metric + "_old"]
        both = a.notna() & b.notna()
        delta = (a[both] - b[both]).abs()
        relative = delta / b[both].abs().clip(lower=1)
        worst = relative.nlargest(5).index
        report["metrics"][metric] = {"compared": int(both.sum()), "exact_equal": int((delta == 0).sum()),
                                      "max_absolute_change": float(delta.max()),
                                      "max_relative_change": float(relative.max()),
                                      "worst_rows": merged.loc[worst, ["district_id", "year", metric + "_new", metric + "_old"]].to_dict("records")}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, default=ROOT / ".cache/boundary-nightlights")
    parser.add_argument("--output", type=Path, default=ROOT / ".cache/nightlights-release")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/remote-sensing/nightlights-boundaries/sources.json")
    parser.add_argument("--products", nargs="+", choices=["harmonized", "viirs", "dmsp"], required=True)
    parser.add_argument("--viirs-verification", "--eog-verification", type=Path, nargs="+",
                        help="Required for native VIIRS: complete, non-overlapping EOG/Earth Engine verification reports")
    parser.add_argument("--release-url", help="GitHub release download URL, without a filename")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    series = {"dmsp_like", "viirs_like"} if "harmonized" in args.products else set()
    series.update(set(args.products) - {"harmonized"})
    absent = series - {i["series"] for i in manifest}
    if absent:
        raise ValueError(f"No pinned source files for requested series: {absent}")
    keys = [(x["series"], x["year"], x.get("satellite", "")) for x in manifest]
    assert len(keys) == len(set(keys)), "Repeated manifest series/year/satellite"
    eog_check = None
    if "viirs" in series:
        if args.viirs_verification is None:
            raise ValueError("Native VIIRS needs an independent EOG source and cloud-coverage verification report")
        reports = [json.loads(p.read_text()) for p in args.viirs_verification]
        checks = [c for report in reports for c in report["checks"]]
        assert len({c["year"] for c in checks}) == len(checks), "Repeated verification years"
        boundary_hashes = {k: digest(args.build / "geometry" / f"{k}_boundaries.parquet") for k in ("district", "ac", "pc")}
        for report in reports:
            assert report["boundary_sha256"] == boundary_hashes
            kinds = {c["reference_kind"] for c in report["checks"]}
            verifier = "verify-earthengine-viirs.py" if kinds == {"earth_engine"} else "verify-eog-viirs.py"
            assert report["code_sha256"] == digest(ROOT / "scripts" / verifier)
            if kinds == {"earth_engine"}:
                assert report["export_code_sha256"] == digest(ROOT / "scripts/export-viirs-verification.js")
            assert report["all_study_regions_have_observations"] == (not any(v for c in report["checks"] for v in c["regions_with_no_observation_pixels"].values()))
        eog_check = {"checks": checks, "boundary_sha256": boundary_hashes,
                     "all_study_regions_have_observations": all(r["all_study_regions_have_observations"] for r in reports),
                     "pixels_without_observations_excluded_from_panels": True,
                     "reports": [{"file": p.name, "sha256": digest(p)} for p in args.viirs_verification]}
        by_year = {c["year"]: c for c in eog_check["checks"]}
        assert set(by_year) == {x["year"] for x in manifest if x["series"] == "viirs"}
        for item in (x for x in manifest if x["series"] == "viirs"):
            source_check = by_year[item["year"]]
            assert source_check["differing_pixel_bits"] == 0
            assert source_check["mirror_sha256"] == item["sha256"]
            assert source_check["compared_pixels"] > 0
            if source_check["reference_kind"] == "eog_original":
                assert source_check["eog_sha256"] == item["publisher_sha256_reported_by_mirror"]
            elif source_check["reference_kind"] == "earth_engine":
                version = "21" if item["year"] <= 2021 else "22"
                assert source_check["asset"] == f"NOAA/VIIRS/DNB/ANNUAL_V{version}/{item['year']}0101"
                assert source_check["bands"] == ["average_masked", "cf_cvg"]
                assert source_check["nodata_export_value"] == -9999
                assert all(t["differing_pixel_bits"] == 0 for t in source_check["tiles"])
            else:
                raise ValueError("Unknown independent VIIRS reference")
    tables, annual_checks = {}, []
    for item in manifest:
        if item["series"] not in series:
            continue
        name = f"{item['series']}_{item['year']}_{item.get('satellite', '')}"
        directory = args.build / "annual" / name
        audit = json.loads((directory / "validation.json").read_text(encoding="utf-8"))
        assert audit["manifest_item"] == item
        assert audit["code_sha256"] == digest(ROOT / "scripts/build-boundary-nightlights.py")
        assert audit["shared_code_sha256"] == digest(ROOT / "scripts/constituency_data.py")
        if item["series"] == "viirs":
            coverage = audit.get("observation_coverage", {})
            assert coverage.get("applied"), "Native VIIRS must apply verified cloud-free coverage masks"
            assert coverage["code_sha256"] == digest(ROOT / "scripts/mask-boundary-viirs.py")
            assert coverage["report_sha256"] in {r["sha256"] for r in eog_check["reports"]}
        if item["series"] == "viirs" and by_year[item["year"]]["reference_kind"] == "earth_engine":
            reference = by_year[item["year"]]
            assert reference["compared_pixels"] == int(np.prod(audit["raster"]["shape"]))
            first_tile = min(reference["tiles"], key=lambda t: (t["row"], t["col"]))
            assert np.allclose(first_tile["transform"], audit["raster"]["transform"][:6], rtol=0, atol=1e-10)
        for level in ("district", "ac", "pc"):
            assert audit["boundary_sha256"][level] == digest(args.build / "geometry" / f"{level}_boundaries.parquet")
            annual = pd.read_parquet(directory / f"{level}.parquet")
            if item["series"] == "viirs":
                assert digest(directory / f"{level}.parquet") == coverage["panels_sha256"][level]
                counts = {r["region_id"]: r["pixels_without_observations"] for r in by_year[item["year"]]["regions_with_no_observation_pixels"][level]}
                assert annual.pixels_without_observations.tolist() == [counts.get(r, 0) for r in annual.region_id]
                assert (annual.valid_pixels <= annual.grid_pixels-annual.pixels_without_observations).all()
            saved_sums = annual.set_index("region_id")["sum"]
            for pixel_check in audit["independent_checks"][level]:
                actual = saved_sums[pixel_check["region_id"]]
                if pd.notna(actual):
                    assert np.isclose(actual, pixel_check["production_sum"], rtol=1e-12, atol=1e-8)
            tables.setdefault((level, item["series"]), []).append(annual)
            assert all(c["unexplained_differences"] == 0 for c in audit["independent_checks"][level])
        annual_checks.append(audit)
    summary = {"products": args.products, "panels": {},
               "packaging_code_sha256": digest(__file__),
               "requirements_sha256": digest(ROOT / "requirements-constituency-data.txt"),
               "source_manifest_sha256": digest(args.manifest),
               "annual_rasters_verified": len(annual_checks),
               "independent_region_year_checks": sum(len(v) for a in annual_checks for v in a["independent_checks"].values()),
               "boundaries": json.loads((args.build / "geometry/boundary-preparation.json").read_text()),
               "source_shapefile_sha256": {str(p.relative_to(ROOT)): digest(p)
                                           for folder in ("data/administrative/districts/census-2011", "data/electoral/parliamentary-constituencies/national")
                                           for p in (ROOT / folder).iterdir()
                                           if p.suffix in (".shp", ".shx", ".dbf", ".prj")},
               "limitations": ["Fixed boundary editions, not historical election boundaries for every year.",
                               "AC edition is incomplete; Sangha excluded as non-territorial.",
                               "District code 0 is an unassigned area, not a Census district.",
                               "Pixel-centre membership; means are per-pixel, sums are sums of values, not radiant flux."]}
    if eog_check:
        (args.output / "viirs-source-verification.json").write_text(json.dumps(eog_check, indent=2) + "\n", encoding="utf-8")
        summary["native_viirs_source_verification_sha256"] = digest(args.output / "viirs-source-verification.json")
    for key, parts in tables.items():
        table = pd.concat(parts, ignore_index=True).sort_values(["region_id", "year", "satellite"])
        summary["panels"]["_".join(key)] = check(table, ["region_id", "year", "satellite"])
        tables[key] = table
    common = ["region_id", "source_id", "region_name", "state_name", "boundary_edition", "geometry_repaired", "status", "area_km2", "year"]
    files = []
    for level in ("district", "ac", "pc"):
        for product in args.products:
            if product == "harmonized":
                parts = []
                for s in ("dmsp_like", "viirs_like"):
                    table = tables[(level, s)].drop(columns=["series", "satellite", "period"])
                    parts.append(table.rename(columns={c: s + "_" + c for c in table.columns if c not in common}))
                result = parts[0].merge(parts[1], on=common, how="outer", validate="one_to_one").sort_values(["region_id", "year"])
                if level == "district":
                    summary["existing_district_comparison"] = benchmark_districts(result)
            else:
                result = tables[(level, product)]
            for extension in ("csv", "parquet"):
                path = args.output / f"nightlights_{level}_{product}.{extension}"
                if extension == "csv":
                    result.to_csv(path, index=False)
                    reread = pd.read_csv(path, dtype={"source_id": str})
                else:
                    result.to_parquet(path, index=False)
                    reread = pd.read_parquet(path)
                assert len(result) == len(reread) and result.columns.tolist() == reread.columns.tolist()
                for col in result.select_dtypes(include="number"):
                    assert np.allclose(result[col], reread[col], rtol=1e-12, atol=1e-8, equal_nan=True), col
                record = {"geography": level, "product": product, "file": path.name,
                              "bytes": path.stat().st_size, "sha256": digest(path), "rows": len(result),
                              "years": [int(result.year.min()), int(result.year.max())]}
                if args.release_url:
                    record["url"] = args.release_url.rstrip("/") + "/" + path.name
                files.append(record)
    (args.output / "validation.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (args.output / "annual-validation.json").write_text(json.dumps(annual_checks, indent=2) + "\n", encoding="utf-8")
    (args.output / "sources.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (args.output / "downloads.json").write_text(json.dumps(files, indent=2) + "\n", encoding="utf-8")
    (args.output / "SHA256SUMS.txt").write_text("".join(f"{f['sha256']}  {f['file']}\n" for f in files), encoding="utf-8")
    print(json.dumps({"files": len(files), "rasters": len(annual_checks), "checks": summary["independent_region_year_checks"]}))


if __name__ == "__main__":
    main()
