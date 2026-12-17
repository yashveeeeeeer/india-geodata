"""Render a small display-only preview from the original Census 2011 bundle."""
from hashlib import sha256
from io import BytesIO
from itertools import groupby
import json
from pathlib import Path
from zipfile import ZipFile

import shapefile

DOCS = Path(__file__).resolve().parents[1] / "docs"


def preview():
    groups = json.loads((DOCS / "_data/grouped_downloads.json").read_bytes())
    group = next(g for g in groups if g["name"] == "admin-districts")
    bundle = next(f for f in group["files"] if f["id"] == "census-2011")
    content = (DOCS / bundle["url"].lstrip("/")).read_bytes()
    if sha256(content).hexdigest() != bundle["sha256"]:
        raise ValueError("Unexpected Census district source")
    with ZipFile(BytesIO(content)) as archive:
        if b"WGS_1984" not in archive.read("2011_Dist.prj"):
            raise ValueError("Preview requires geographic WGS 84")
        reader = shapefile.Reader(**{ext: BytesIO(archive.read("2011_Dist." + ext))
                                     for ext in ("shp", "shx", "dbf")})
    result = {}
    for row in reader.iterShapeRecords():
        record = row.record
        key = str(record.censuscode)
        if key in result or not key.isdigit() or row.shape.shapeType != shapefile.POLYGON:
            raise ValueError("Check Census district identifiers and geometry")
        # Equirectangular display centred near 22 N. Quantize at screen resolution.
        paths = []
        offsets = [*row.shape.parts, len(row.shape.points)]
        for a, b in zip(offsets, offsets[1:]):
            points = ((round((x - 67) * 22), round((38 - y) * 24))
                      for x, y in row.shape.points[a:b])
            path = [xy for xy, _ in groupby(points)]
            if len(set(path)) >= 3:
                paths.append("M" + " ".join(f"{x},{y}" for x, y in path) + "Z")
        result[key] = [record.DISTRICT, record.ST_NM, "".join(paths)]
    if len(result) != 641 or result["0"][0] != "Data Not Available" or result["617"][0] != "Cuddalore":
        raise ValueError("Unexpected 2011 district coverage")
    return result


if __name__ == "__main__":
    target = DOCS / "downloads/districts/preview.json"
    target.write_text(json.dumps(preview(), separators=(",", ":")), encoding="utf-8")
