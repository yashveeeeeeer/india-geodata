"""Build the amrut land use map from the pinned source files."""
import pandas as pd

from detailed_bounds import recover
from layers import inputs
from map_parts import inventory, text

COLUMNS = ["id", "Code", "Class", "Sub_Class", "city", "ULB_Code"]


def fields(name, raw):
    status = pd.Series(pd.NA, index=raw.index, dtype="string")
    city = raw.ULB_Code if "ULB_Code" in raw else raw.city
    frame = pd.DataFrame({"source_id": text(raw.id), "city_or_ulb": text(city),
                          "use_code": text(raw.Code), "land_class": text(raw.Class),
                          "subclass": text(raw.Sub_Class)})
    status.loc[frame.land_class.isna() & frame.subclass.isna()] = "unclassified"
    status.loc[frame.city_or_ulb.isna()] = "missing_city"
    return frame, status


def coast(source, out):
    expected = {"AN": 35, "GA": 30, "KR": 32, "PD": 34, "TN": 33, "WB": 19}
    recover(source, out, "amrut-land-use", 9, COLUMNS, fields,
            ["land_class", "subclass", "use_code"], expected)


def build(source, out):
    paths = sorted(source.glob("raw-*.parquet"))
    assert len(paths) == 19
    inventory(paths, out, "amrut-land-use", COLUMNS, fields,
              ["land_class", "subclass", "use_code"])
    coast(source, out)


if __name__ == "__main__":
    build(*inputs("urban/amrut-land-use"))
