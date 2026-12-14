"""Build catalogue copies from the original DataMeet municipal layers."""
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree
import json
import zipfile

from pyproj import CRS, Transformer
from shapely import make_valid, transform
from shapely.geometry import mapping, shape

BASE = Path(__file__).resolve().parents[1] / "data/urban/municipal-boundaries"
OFFICES = {
    "ahmedabad/Ward_office.geojson": "Ward Office",
    "ahmedabad/Zonal_office.geojson": "Zonal Office",
}
KOCHI = "kochi/KCH_wards.geojson"
KANPUR = "kanpur/Kanpur_wards.geojson"
MUMBAI = "mumbai/bmc_electoral_wards_2017"


def office_records(folder):
    def record(name, coords):
        return name, tuple(round(float(value), 9) for value in coords[:2])

    tree = ElementTree.parse(BASE / "ahmedabad/AMC Facilities.kml")
    expected = Counter(
        record(point.findtext("{*}name"), point.findtext(".//{*}coordinates").strip().split(","))
        for group in tree.findall(".//{*}Folder") if group.findtext("{*}name") == folder
        for point in group.findall("{*}Placemark")
    )
    return record, expected


def read_collection(source):
    text = (BASE / source).read_text(encoding="utf-8-sig")
    if source in OFFICES:
        # These mirrors have a second, incomplete JSON fragment after the collection.
        obj, _ = json.JSONDecoder().raw_decode(text)
        record, expected = office_records(OFFICES[source])
        found = Counter(record(f["properties"]["Name"], f["geometry"]["coordinates"])
                        for f in obj["features"])
        if not expected or found != expected:
            raise ValueError(f"{source} disagrees with AMC Facilities.kml")
        return obj
    if source == KOCHI:
        return {"type": "FeatureCollection",
                "features": [json.loads(line) for line in text.splitlines() if line.strip()]}
    return json.loads(text)


def kanpur_transform():
    with zipfile.ZipFile(BASE / "kanpur/Kanpur_wards-SHP.zip") as archive:
        wkt = archive.read("ward/Kanpur Ward Boundaries.prj").decode()
    if CRS.from_wkt(wkt).to_epsg() != 3857:
        raise ValueError("Check Kanpur source projection")
    return Transformer.from_crs(3857, 4326, always_xy=True).transform


def build(source):
    obj = read_collection(source)
    project = kanpur_transform() if source == KANPUR else None
    repaired = 0
    for feature in obj["features"]:
        original = feature["geometry"]
        geom = shape(original)
        if not geom.is_valid:
            geom = make_valid(geom)
            repaired += 1
        if project:
            geom = transform(geom, project, interleaved=False)
        if not geom.is_valid or geom.is_empty:
            raise ValueError(f"Review geometry in {source}")
        west, south, east, north = geom.bounds
        if not (65 < west <= east < 99 and 5 < south <= north < 38):
            raise ValueError(f"Check coordinates in {source}")
        if project or (source not in OFFICES and source not in (KOCHI, MUMBAI)):
            # Keep every part of a repair, including collapsed lines and points.
            feature["geometry"] = mapping(geom)
    obj.pop("crs", None)
    output = (BASE / source).with_suffix(".checked.geojson")
    with output.open("w", encoding="utf-8", newline="\n") as stream:
        features = obj.pop("features")
        header = json.dumps(obj, ensure_ascii=False, allow_nan=False)
        stream.write(header[:-1] + ', "features": [\n')
        for i, feature in enumerate(features):
            if i:
                stream.write(",\n")
            stream.write(json.dumps(feature, ensure_ascii=False, allow_nan=False, separators=(",", ":")))
        stream.write("\n]}\n")
    print(source, len(features), repaired)


if __name__ == "__main__":
    metadata = json.loads((BASE / "metadata.json").read_bytes())
    for path in metadata["storage"]["archive_only"]:
        build(path)
