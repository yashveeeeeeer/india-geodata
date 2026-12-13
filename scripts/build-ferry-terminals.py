"""Keep OSM port geometry and classify ferry terminals without guessing at names."""
import argparse
import shutil
import tempfile
import zipfile
from pathlib import Path

import geopandas as gpd

from india_release import digest, gis, manifest, outline, table


def build(source, out):
    path = source / "hotosm_ind_sea_ports_osm_gpkg.zip"
    if digest(path) != "f71d548b1a340242a0a75719354541cba80b5ea5881ffd7b3fa13be956bbdac2":
        raise ValueError("Verify HOT extract edition")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as archive:
        raw = Path(tmp) / "sea_ports.gpkg"
        raw.write_bytes(archive.read(raw.name))
        data = gpd.read_file(raw, layer="sea_ports").to_crs(4326)
    data["feature_type"] = data.geom_type
    data["meets_outline"] = data.intersects(outline())
    data["group_name"] = data.amenity.eq("ferry_terminal").fillna(False).map(
        {True: "ferry_terminal", False: "other_port_feature"})
    if len(data) != 772 or data.geometry.is_empty.any() or not data.is_valid.all():
        raise ValueError("Unexpected source coverage")
    ferry = data[data.group_name.eq("ferry_terminal")]
    others = data[data.group_name.eq("other_port_feature")]
    if len(ferry) != 681 or len(others) != 91:
        raise ValueError("Review changes in feature selection")
    for name, frame in [("ferry-terminals", ferry), ("other-port-features", others)]:
        gis(out / (name + ".gpkg"), frame)
        gis(out / (name + ".geojson.zip"), frame)
    table(out / "feature-index.csv", data.drop(columns="geometry"))
    shutil.copyfile(path, out / path.name)
    manifest(out, [path], dict(features=len(data), terminals=len(ferry), other=len(others),
             points=int(ferry.geom_type.eq("Point").sum()), polygons=int(ferry.geom_type.eq("Polygon").sum()),
             terminals_off_outline=int((~ferry.meets_outline).sum()),
             other_off_outline=int((~others.meets_outline).sum())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
