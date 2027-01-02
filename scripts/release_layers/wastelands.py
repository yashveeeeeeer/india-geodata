"""Build the wastelands map from the pinned source files."""
import pandas as pd

from layers import inputs
from map_parts import inventory, text

COLUMNS = ["id", "lname", "LUCODE", "LU_CODE1", "LU_CODE_1", "Lu_Code", "LU_CODE_2", "lu_code_3", "WASTELAND", "WL_Desc", "CLASS_NAME", "Descripti", "Descriptio", "LU_DISCRIP", "DESCRIPTIO_1", "WC_0809", "DESC_0809"]


def fields(name, raw):
    status = pd.Series(pd.NA, index=raw.index, dtype="string")
    frame = pd.DataFrame({"source_id": text(raw.id), "state_tag": text(raw.lname)})
    if "0809." in name:
        frame["edition"] = "2008-09"
        frame["class_code"] = text(raw.WC_0809)
        frame["class_name"] = text(raw.DESC_0809)
        context = frame.class_code.eq("999")
        assert context.equals(frame.class_name.eq("Non Wasteland Area"))
        status.loc[context] = "non_wasteland"
    else:
        frame["edition"] = "2005"
        # Each state populated one of six code fields and one of seven labels.
        for target, keys in [("class_code", COLUMNS[2:8]), ("class_name", COLUMNS[8:15])]:
            assert raw[keys].notna().sum(axis=1).eq(1).all()
            result = text(raw[keys[0]])
            for key in keys[1:]:
                result = result.fillna(text(raw[key]))
            frame[target] = result
    status.loc[frame.class_code.isna() | frame.class_name.isna()] = "incomplete_class"
    return frame, status


def build(source, out):
    paths = sorted(source.glob("raw-*.parquet"))
    assert len(paths) == 3
    inventory(paths, out, "wastelands", COLUMNS, fields,
              ["class_code", "class_name"], period=["edition"])


if __name__ == "__main__":
    build(*inputs("environment/wastelands"))
