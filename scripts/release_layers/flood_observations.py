"""Build the flood observations map from the pinned source files."""
import pandas as pd

from layers import inputs
from map_parts import inventory, text

COLUMNS = ["from_time", "to_time", "gridcode", "grid_code", "value", "dn"]


def fields(name, raw):
    status = pd.Series(pd.NA, index=raw.index, dtype="string")
    frame = pd.DataFrame(index=raw.index)
    frame["source_region"] = name.split("_")[1]
    for col, target in [("from_time", "start_time"), ("to_time", "end_time")]:
        times = pd.to_datetime(raw[col], errors="coerce", format="%d-%m-%Y %H:%M")
        frame[target] = times.dt.strftime("%Y-%m-%d %H:%M").astype("string")
    # A file may have several candidate fields, but only one per record.
    codes = raw.reindex(columns=COLUMNS[2:]).apply(pd.to_numeric, errors="coerce")
    count = codes.notna().sum(axis=1)
    assert count.le(1).all()
    frame["value_field"] = codes.notna().idxmax(axis=1).astype("string")
    frame["map_value"] = codes.sum(axis=1, min_count=1)
    status.loc[~frame.map_value.eq(1)] = "other_value"
    status.loc[count.eq(0)] = "no_value"
    status.loc[frame.start_time.gt(frame.end_time)] = "reversed_interval"
    status.loc[frame.start_time.isna() | frame.end_time.isna()] = "missing_time"
    frame["map_value"] = frame.map_value.astype("Int32")
    return frame, status


def build(source, out):
    paths = sorted(source.glob("raw-*.parquet"))
    assert len(paths) == 25
    inventory(paths, out, "flood-observations", COLUMNS, fields,
              ["map_value"], period=["start_time", "end_time"])


if __name__ == "__main__":
    build(*inputs("environment/flood-observations"))
