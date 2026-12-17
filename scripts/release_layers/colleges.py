"""Match each 2020 NCOG college point to the state and district on its AISHE record."""
import numpy as np
import pandas as pd
import shapely as sh

from layers import country, csv, districts, export, inputs, locate, read_layer


def build(source, out):
    fields = ["aishecode", "collegeins", "surveyyear", "affiliatin", "collegetyp", "management",
              "yearofesta", "location", "city", "state", "statelgdco", "district", "districtlg",
              "pincode", "longitude", "latitude", "aishe_code", "survey_yea"]
    table = read_layer(source / "raw-colleges.parquet", fields)
    assert len(table) == 25443 and table.aishecode.is_unique
    assert table.aishecode.str.fullmatch("C-[0-9]+").all() and table.surveyyear.eq(2020).all()
    assert (table.aishe_code.eq("NULL") | table.aishecode.eq("C-" + table.aishe_code)).all()
    assert table.survey_yea.isin(["2020", "NULL"]).all()
    assert table.geom_type.eq("MultiPoint").all() and (sh.get_num_geometries(table.geometry.to_numpy()) == 1).all()
    table.geometry = sh.get_geometry(table.geometry.to_numpy(), 0)
    assert np.allclose(table.geometry.x, table.longitude, atol=1e-6, rtol=0)
    assert np.allclose(table.geometry.y, table.latitude, atol=1e-6, rtol=0)
    table = table.drop(columns=["aishe_code", "survey_yea", "longitude", "latitude"]).rename(columns={
        "aishecode": "aishe_code", "collegeins": "college", "surveyyear": "survey_year",
        "affiliatin": "affiliated_to", "collegetyp": "college_type", "yearofesta": "established",
        "statelgdco": "state_lgd", "districtlg": "dist_lgd"})
    for column in ["college", "affiliated_to", "college_type", "city", "pincode", "location", "management"]:
        table[column] = table[column].str.strip().replace({"NULL": None, "": None})
    assert table.college.notna().all() and table.pincode.dropna().str.fullmatch("[1-9][0-9]{5}").all()
    table["year_withheld"] = ~table.established.between(1800, 2020)
    assert table.loc[table.year_withheld, "aishe_code"].tolist() == ["C-63570"]
    table["established"] = table.established.mask(table.year_withheld).astype("Int64")
    points = table.geometry.to_numpy()
    ids = locate(points, districts(source))
    table["shared_point"] = table.geometry.duplicated(False)
    table["map_status"] = np.select(
        [~sh.contains(country(), points), ids == 0, table.state_lgd.ne(ids // 10000),
         table.dist_lgd.ne(ids % 10000)],
        ["outside_outline", "district_unresolved", "state_mismatch", "district_mismatch"], "matched")
    mapped = table.loc[table.map_status.eq("matched")].copy()
    assert len(mapped) == 19959 and mapped.aishe_code.is_unique
    assert not table.loc[table.year_withheld, "established"].notna().any()
    print(table.map_status.value_counts().to_dict(), mapped.state_lgd.nunique(), mapped.dist_lgd.nunique())
    print("Shared points", mapped.shared_point.sum(), "distinct locations", mapped.geometry.nunique())
    csv(out, "college-directory", table.drop(columns="geometry"))
    export(out, "colleges", mapped)


if __name__ == "__main__":
    build(*inputs("education/colleges"))
