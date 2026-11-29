"""Reproduce Yanam map-sample distances without changing source geometry."""

import argparse
import json
import unicodedata
from pathlib import Path

import geopandas as gpd
import numpy as np
from pyproj import Transformer
from shapely.geometry import Point, box

HERE = Path(__file__).resolve().parent


def recheck(datameet_shp, soi_parquet, ipums_zip):
    controls = json.loads((HERE / "yanam-controls.json").read_text())
    fit = next(item for item in controls if "py09" in item["file"])
    ground = np.array(fit["ground"])
    paper = np.array(fit["coordinates"])
    matrix = np.linalg.lstsq(
        np.c_[ground, np.ones(len(ground))], paper, rcond=None
    )[0]
    inverse = np.linalg.inv(np.vstack([matrix.T, [0, 0, 1]]))
    to_wgs84 = Transformer.from_crs(32644, 4326, always_xy=True)

    soi = gpd.read_parquet(soi_parquet)
    names = soi.District.map(
        lambda value: unicodedata.normalize("NFKD", str(value))
        .encode("ascii", "ignore").decode().upper()
    )
    ipums = gpd.read_file("zip://" + str(Path(ipums_zip).resolve()))
    datameet = gpd.read_file(datameet_shp, bbox=(82, 16.5, 82.5, 17))
    geometries = {
        "SOI": soi[names.eq("YANAM")].to_crs(32644).geometry.union_all(),
        "IPUMS": ipums[ipums.ADMIN_NAME.eq("Yanam")]
        .to_crs(32644).geometry.union_all(),
        "DataMeet": datameet[datameet.PC_NAME.eq("PONDICHERRY")]
        .clip(box(82, 16.5, 82.5, 17)).to_crs(32644).geometry.union_all(),
    }
    if any(geometry.is_empty for geometry in geometries.values()):
        raise ValueError("One or more source selectors returned no geometry")
    results = []
    samples = json.loads((HERE / "yanam-samples.json").read_text())
    for sample in samples:
        east, north, _ = inverse @ np.r_[sample["pdf_xy"], 1]
        point = Point(east, north)
        lon, lat = to_wgs84.transform(east, north)
        results.append({
            "label": sample["label"], "lon": lon, "lat": lat,
            "candidate": {
                name: {
                    "distance_to_boundary_m": round(geometry.boundary.distance(point), 1),
                    "contains": bool(geometry.covers(point)),
                } for name, geometry in geometries.items()
            },
        })
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datameet-shp", required=True)
    parser.add_argument("--soi-parquet", required=True)
    parser.add_argument("--ipums-zip", required=True)
    args = parser.parse_args()
    print(json.dumps(recheck(args.datameet_shp, args.soi_parquet, args.ipums_zip), indent=2))
