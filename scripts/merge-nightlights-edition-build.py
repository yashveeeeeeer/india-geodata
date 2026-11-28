#!/usr/bin/env python3
"""Combine independently verified edition batches without recalculating existing data."""

import argparse
import json
from pathlib import Path
import shutil

from constituency_data import ROOT, digest


def merge_annual(base, extra):
    original = json.loads((base / "validation.json").read_text())
    additional = json.loads((extra / "validation.json").read_text())
    for field in ("manifest_item", "source", "code_sha256", "shared_code_sha256", "observation_coverage"):
        assert original[field] == additional[field], field
    assert original["code_sha256"] == digest(ROOT / "scripts/build-nightlights-editions.py")
    for edition in set(original["boundary_sha256"]) & set(additional["boundary_sha256"]):
        for field in ("boundary_sha256", "panels_sha256", "independent_checks"):
            assert original[field][edition] == additional[field][edition], (field, edition)
    provenance = {"code_sha256": digest(__file__), "original_validation_sha256": digest(base / "validation.json"),
                  "additional_validation_sha256": digest(extra / "validation.json")}
    for edition, expected in additional["panels_sha256"].items():
        source = extra / f"{edition}.parquet"
        assert digest(source) == expected
        if (base / source.name).exists():
            assert digest(base / source.name) == expected
        else:
            shutil.copyfile(source, base / source.name)
    for field in ("boundary_sha256", "independent_checks", "panels_sha256"):
        original[field].update(additional[field])
    original["merged_batches"] = provenance
    (base / "validation.json").write_text(json.dumps(original, indent=2) + "\n", encoding="utf-8")


def merge_monthly(base, extra):
    original = json.loads((base / "validation.json").read_text())
    additional = json.loads((extra / "validation.json").read_text())
    for field in ("code_sha256", "shared_code_sha256", "months", "sources", "partial_year", "weighting",
                  "negative_observed_radiance", "independent_temporal_checks"):
        assert original[field] == additional[field], field
    assert original["code_sha256"] == digest(ROOT / "scripts/build-viirs-partial-year.py")
    provenance = {"code_sha256": digest(__file__), "original_validation_sha256": digest(base / "validation.json"),
                  "additional_validation_sha256": digest(extra / "validation.json")}
    for edition, expected in additional["boundary_sha256"].items():
        if edition in original["boundary_sha256"]:
            assert original["boundary_sha256"][edition] == expected
        else:
            original["boundary_sha256"][edition] = expected
    for name, expected in additional["panels_sha256"].items():
        source = extra / name
        assert digest(source) == expected
        if name in original["panels_sha256"]:
            assert digest(base / name) == expected == original["panels_sha256"][name]
        else:
            assert not (base / name).exists()
            shutil.copyfile(source, base / name)
            original["panels_sha256"][name] = expected
    for period, checks in additional["independent_checks"].items():
        for edition, values in checks.items():
            if edition in original["independent_checks"][period]:
                assert original["independent_checks"][period][edition] == values
            else:
                original["independent_checks"][period][edition] = values
    original["merged_batches"] = provenance
    (base / "validation.json").write_text(json.dumps(original, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--additional", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True, help="Complete latest prepared edition registry")
    args = parser.parse_args()
    registry = json.loads((args.geometry / "editions.json").read_text(encoding="utf-8"))
    assert registry["code_sha256"] == digest(ROOT / "scripts/prepare-nightlights-editions.py")
    manifest = json.loads((ROOT / "data/remote-sensing/nightlights-boundaries/sources.json").read_text())
    # Preflight every input before installing any batch.
    for item in manifest:
        name = f"{item['series']}_{item['year']}_{item.get('satellite', '')}"
        reports = []
        for root in (args.build, args.additional):
            report = json.loads((root / "annual" / name / "validation.json").read_text())
            reports.append(report)
            assert report["manifest_item"] == item
            assert report["code_sha256"] == digest(ROOT / "scripts/build-nightlights-editions.py")
            assert "merged_batches" not in report, "A batch must only be merged once"
            for edition, expected in report["panels_sha256"].items():
                assert digest(root / "annual" / name / f"{edition}.parquet") == expected
        for field in ("manifest_item", "source", "code_sha256", "shared_code_sha256", "observation_coverage"):
            assert reports[0][field] == reports[1][field], (name, field)
        for edition in set(reports[0]["boundary_sha256"]) & set(reports[1]["boundary_sha256"]):
            for field in ("boundary_sha256", "panels_sha256", "independent_checks"):
                assert reports[0][field][edition] == reports[1][field][edition], (name, field, edition)
    for root in (args.build, args.additional):
        report = json.loads((root / "monthly-panels/validation.json").read_text())
        for filename, expected in report["panels_sha256"].items():
            assert digest(root / "monthly-panels" / filename) == expected
    for entry in registry["editions"]:
        if not entry["available"]:
            continue
        source = args.geometry / entry["prepared_file"]
        assert digest(source) == entry["prepared_sha256"]
        previous = args.build / "geometry" / source.name
        if previous.exists():
            assert digest(previous) == entry["prepared_sha256"], "Existing geometry changed"
    for item in manifest:
        name = f"{item['series']}_{item['year']}_{item.get('satellite', '')}"
        merge_annual(args.build / "annual" / name, args.additional / "annual" / name)
    merge_monthly(args.build / "monthly-panels", args.additional / "monthly-panels")
    for source in args.geometry.iterdir():
        if source.suffix in (".json", ".parquet", ".csv"):
            shutil.copyfile(source, args.build / "geometry" / source.name)
    print("Verified edition batches combined; existing region values preserved", flush=True)


if __name__ == "__main__":
    main()
