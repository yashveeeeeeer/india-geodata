"""Join the annual DGT score tables to one edition of the ITI directory."""
from decimal import Decimal
import re

import numpy as np
import pandas as pd
import pymupdf
import shapely as sh

from layers import country, csv, districts, export, inputs, locate, read_layer


def scores(source, year, count):
    number = r"(?:[0-9]+(?:\.[0-9]+)?|NG)"
    record = re.compile(r"\b(\d+)\s+([A-Z]{2}\d{8}|CFI\d{7}|G 32000622)\s+"
                        + rf"((?:{number}\s+){{8}}{number})\b")
    data = []
    with pymupdf.open(source / f"raw-grades-{year}.pdf") as doc:
        for page in list(doc)[1:]:
            for serial, code, fields in record.findall(" ".join(page.get_text().split())):
                values = fields.split()
                assert int(serial) == len(data) + 1
                grade = values[-1]
                if grade != "NG":
                    assert Decimal(grade) == sum(map(Decimal, values[:-1]))
                    assert 0 <= Decimal(grade) <= 10
                data.append([code, f"{year}-{(year + 1) % 100:02}", int(serial),
                             page.number + 1, grade == "NG",
                             *[None if v == "NG" else float(v) for v in values]])
    assert len(data) == count
    return pd.DataFrame(data, columns=["iti_code", "academic_year", "serial", "pdf_page",
                                       "not_generated", *[f"parameter_{i}" for i in range(1, 9)], "score"])


def build(source, out):
    panel = pd.concat([scores(source, year, n)
                       for year, n in enumerate([14951, 14999, 14580, 14743], 2023)], ignore_index=True)
    assert not panel.duplicated(["iti_code", "academic_year"]).any()
    assert panel.iti_code.nunique() == 15301 and panel.not_generated.sum() == 608
    assert (panel.iti_code == "G 32000622").sum() == 2

    data = read_layer(source / "raw-institutes.parquet", [
        "code", "iti_name", "type", "lgstatenam", "lgdistrict", "state_lgd", "dist_lgd", "longitude", "latitude"])
    assert data.code.is_unique and len(data) == 14331 and data.geom_type.eq("Point").all()
    for field, coord in [("latitude", data.geometry.y), ("longitude", data.geometry.x)]:
        assert np.allclose(data.pop(field).astype(float), coord, rtol=0, atol=1e-5)
    data = data.rename(columns={"code": "iti_code", "type": "type_code", "lgstatenam": "state",
                                "lgdistrict": "district"})
    for name in ("iti_name", "state", "district"):
        data[name] = data[name].str.strip()
    for name in ("state_lgd", "dist_lgd"):
        data[name] = data[name].astype(int)
    points = data.geometry.to_numpy()
    ids = locate(points, districts(source))
    data["at_point"] = data.groupby("geometry").iti_code.transform("size")
    data["map_status"] = np.select([
        ~sh.contains(country(), points), ids == 0, ids // 10000 != data.state_lgd,
        ids % 10000 != data.dist_lgd, data.at_point > 1,
    ], ["outside_outline", "district_unclear", "state_mismatch", "district_mismatch", "shared_point"],
        default="mapped")
    data["years_listed"] = data.iti_code.map(panel.groupby("iti_code").size()).fillna(0).astype(int)
    panel = panel.merge(data[["iti_code", "map_status"]], on="iti_code", how="left", validate="m:1")
    panel["map_status"] = panel.map_status.fillna("no_directory_record")
    available = data[data.map_status == "mapped"].copy()
    assert available.geometry.is_unique and len(available) == 13202
    assert len(panel.query("academic_year == '2026-27' and map_status == 'mapped'")) == 12465
    print(data.map_status.value_counts().to_dict(), panel.map_status.value_counts().to_dict())
    print(pd.crosstab(panel.academic_year, panel.map_status).to_string())
    print("Years", available.years_listed.value_counts().to_dict(), available.dist_lgd.nunique())
    csv(out, "iti-grades", panel)
    csv(out, "iti-directory", data.drop(columns="geometry"))
    export(out, "institutes", available)


if __name__ == "__main__":
    build(*inputs("education/training-institutes"))
