"""Helpers for building dated India extracts outside the Git working tree."""
import hashlib
import json
from pathlib import Path
import zipfile

import geopandas as gpd
import pandas as pd
import shapely

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def outline():
    path = ROOT / "data/administrative/country/india-soi.geojson"
    # Verify the repository blob independently of Windows text checkout settings.
    checksum = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    if checksum != "e5321e2010d060c0bffa3b51a1e691af8fbf6063b848c02c123d61d4084cf820":
        raise ValueError("Unexpected edition of the country outline")
    country = gpd.read_file(path).to_crs(4326).geometry.iloc[0]
    if not country.is_valid:
        country = shapely.make_valid(country)
    shapely.prepare(country)
    return country


def points(frame):
    return gpd.GeoDataFrame(frame, geometry=gpd.points_from_xy(
        frame.longitude, frame.latitude), crs=4326)


def districts():
    path = ROOT / "data/administrative/districts/census-2011/2011_Dist.shp"
    frame = gpd.read_file(path).to_crs(4326)
    frame = frame.loc[frame.censuscode.astype(int) > 0].copy()
    frame["district_id"] = frame.censuscode.astype(int).map("{:03d}".format)
    frame.geometry = frame.geometry.make_valid()
    if len(frame) != 640 or not frame.district_id.is_unique:
        raise ValueError("Expected 640 Census districts")
    return frame.rename(columns={"ST_NM": "state_2011", "DISTRICT": "district_2011"})[
        ["district_id", "state_2011", "district_2011", "geometry"]]


def district_join(frame):
    """Retain all rows and only attribute unambiguous intersections."""
    hits = frame[["geometry"]].sjoin(districts(), how="left", predicate="intersects")
    single = hits.loc[~hits.index.duplicated(keep=False)]
    return frame.join(single[["district_id", "state_2011", "district_2011"]])


def table(path, data):
    data.to_csv(path, index=False, lineterminator="\n")
    if len(pd.read_csv(path, low_memory=False)) != len(data):
        raise ValueError(f"Truncated CSV in {path}")


def gis(path, data):
    """Write then reopen complete EPSG:4326 layers, including zipped GeoJSON."""
    if not data.geometry.is_valid.all() or data.geometry.is_empty.any():
        raise ValueError(f"Invalid geometry for {path}")
    if path.suffix == ".zip":
        member = path.stem
        raw = data.to_json(drop_id=True, ensure_ascii=False).encode()
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(member, raw)
        check = gpd.read_file("zip://" + path.resolve().as_posix())
    elif path.suffix == ".parquet":
        data.to_parquet(path, index=False, compression="zstd")
        check = gpd.read_parquet(path)
    else:
        data.to_file(path, driver="GPKG", layer=path.stem.replace("-", "_"), index=False)
        check = gpd.read_file(path)
    if len(check) != len(data) or check.crs.to_epsg() != 4326 or not check.is_valid.all():
        raise ValueError(f"Validation failed for {path}")


def manifest(out, sources, stats):
    result = dict(inputs={f.name: digest(f) for f in sources}, checks=stats,
                  downloads={f.name: {"bytes": f.stat().st_size, "sha256": digest(f)}
                             for f in sorted(out.iterdir())
                             if f.is_file() and f.name != "manifest.json"})
    (out / "manifest.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False))
