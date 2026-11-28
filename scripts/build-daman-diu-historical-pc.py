"""Prepare the whole-UT 2004 PC identity from existing reviewed source polygons."""
import argparse
import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import shapely

from constituency_data import ROOT, digest

EVIDENCE = ROOT / "data/electoral/historical-review/daman-diu-2004"
EDITION = "historical-pc-daman-diu-2004"
STEM = "india-pc-daman-diu-2004-research"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--existing-registry", type=Path, required=True)
    args = parser.parse_args()
    provenance = json.loads((EVIDENCE / "provenance.json").read_text(encoding="utf-8"))
    for name, item in provenance["inputs"].items():
        assert digest(EVIDENCE / name) == item["sha256"], name
    districts = gpd.read_parquet(EVIDENCE / "source-districts.parquet")
    fort = gpd.read_parquet(EVIDENCE / "source-fort.parquet")
    assert len(districts) == 2 and set(districts.District) == {"DAMAN", "DIU"}
    assert len(fort) == 1 and fort.objectid.iloc[0] == 7088
    assert districts.crs.equals(4326, ignore_axis_order=True)
    assert fort.crs.equals(4326, ignore_axis_order=True)
    districts = districts.to_crs(4326)
    fort = fort.to_crs(4326)
    assert districts.is_valid.all() and fort.is_valid.all()
    geometry = shapely.union_all([*districts.geometry, *fort.geometry])
    frame = gpd.GeoDataFrame([{
        "state_code": "U04", "state": "Daman & Diu", "pc_no": 1,
        "pc_name": "Daman & Diu", "verified_election_year": 2004,
        "delimitation_reference": "1987 Reorganisation Act, sections 4 and 9",
        "geometry_reference": "Later SOI districts and coastal Simbor fort outline",
        "geometry_status": "approximate research extent including tidal and water areas",
        "fixed_boundary_series": True, "source_districts": "DAMAN; DIU",
        "coastal_supplement_objectid": 7088, "geometry": geometry,
    }], crs=4326)
    assert frame.is_valid.all() and not frame.is_empty.any()
    args.output.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(args.output / (STEM + ".parquet"), index=False)
    frame.to_file(args.output / (STEM + ".geojson"), driver="GeoJSON")
    spec = importlib.util.spec_from_file_location("prepare", ROOT / "scripts/prepare-nightlights-editions.py")
    prepare = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prepare)
    entry = {
        "id": EDITION, "level": "PC", "region": "Daman & Diu",
        "label": "2004 reference -- Daman & Diu research (1 PC)",
        "vintage": "1987 whole-UT framework; verified 2004 identity; later research geometry",
        "license": "Publisher mirror CC0; SOI and coastal source attribution retained",
        "source_url": "https://bombayhighcourt.gov.in/bhc/libweb/legislation/actc/1987.18.pdf",
        "caution": "Later research geometry, including Simbor and tidal areas. Not an exact 2004 shoreline or certified boundary.",
    }
    prepared, _ = prepare.prepare(frame, entry, ["state_code", "pc_no"], "pc_name", "state")
    prepared["fixed_boundary_series"] = True
    prepared["verified_election_year"] = 2004
    prepared["geometry_status"] = frame.geometry_status.iloc[0]
    geometry_dir = args.output / "geometry"
    geometry_dir.mkdir(exist_ok=True)
    prepared.to_parquet(geometry_dir / (EDITION + ".parquet"), index=False)
    entry.update(available=True, prepared_file=EDITION + ".parquet",
                 prepared_sha256=digest(geometry_dir / (EDITION + ".parquet")),
                 rows=1, computed_regions=1, bounds=prepared.total_bounds.tolist())
    # Keep the completed national raster crop extent, without recomputing it.
    existing = json.loads(args.existing_registry.read_text(encoding="utf-8"))["editions"]
    assert EDITION not in {row["id"] for row in existing}
    for item in existing:
        item["reuse_original_level"] = "unchanged"
    (geometry_dir / "editions.json").write_text(json.dumps({"editions": [*existing, entry]}, indent=2) + "\n", encoding="utf-8")
    monthly = args.output / "monthly-geometry"
    monthly.mkdir(exist_ok=True)
    prepared.to_parquet(monthly / entry["prepared_file"], index=False)
    (monthly / "editions.json").write_text(json.dumps({"editions": [entry]}, indent=2) + "\n", encoding="utf-8")
    receipt = {"checked_on": "2026-11-29", "code_sha256": digest(__file__),
               "provenance_sha256": digest(EVIDENCE / "provenance.json"),
               "boundary_files": {p.name: digest(p) for p in args.output.glob(STEM + ".*")},
               "edition": entry, "publication_gate": "pending_independent_review"}
    (args.output / "boundary-build.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print("Prepared one Daman & Diu research extent; independent checks required.")


if __name__ == "__main__":
    main()
