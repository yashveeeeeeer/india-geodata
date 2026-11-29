"""Report source geometry without repair, shifting, clipping or publication."""

import argparse
import hashlib
import json
from pathlib import Path

import geopandas as gpd


def inspect(path, archive=None):
    frame = gpd.read_file(path)
    if frame.crs is None:
        raise ValueError("Source CRS is absent; do not assign one by assumption")
    missing = int(frame.geometry.isna().sum())
    empty = int(frame.geometry.is_empty.sum())
    invalid = int((frame.geometry.notna() & ~frame.geometry.is_valid).sum())
    projected = frame.to_crs(6933)
    result = {
        "rows": len(frame),
        "crs": str(frame.crs),
        "missing": missing,
        "empty": empty,
        "invalid": invalid,
        "bounds_wgs84": frame.to_crs(4326).total_bounds.tolist(),
        "area_epsg6933_km2": float(projected.area.sum() / 1e6),
        "overlap_km2": None,
        "scope": "Structural screening only; not historical or positional verification",
    }
    if not (missing or empty or invalid):
        result["overlap_km2"] = float(
            (projected.area.sum() - projected.geometry.union_all().area) / 1e6
        )
    if archive:
        original = Path(archive).read_bytes()
        result["archive_bytes"] = len(original)
        result["archive_sha256"] = hashlib.sha256(original).hexdigest()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry", help="Original polygon shapefile or readable archive")
    parser.add_argument("--archive", help="Unchanged download to checksum")
    args = parser.parse_args()
    print(json.dumps(inspect(args.geometry, args.archive), indent=2, allow_nan=False))
