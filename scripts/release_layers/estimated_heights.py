"""Build the estimated heights map from the pinned source files."""
import pandas as pd

from detailed_bounds import recover
from layers import inputs
from map_parts import inventory, text

COLUMNS = ["FID", "Height"]


def fields(name, raw):
    status = pd.Series(pd.NA, index=raw.index, dtype="string")
    frame = pd.DataFrame({"source_id": text(raw.FID), "height_m": raw.Height})
    status.loc[~raw.Height.gt(0) | raw.Height.eq(float("inf"))] = "invalid_height"
    return frame, status


def coast(source, out):
    recover(source, out, "estimated-heights", 5, COLUMNS, fields, ["height_m"])


def build(source, out):
    paths = sorted(source.glob("raw-*.parquet"))
    assert len(paths) == 2
    inventory(paths, out, "estimated-heights", COLUMNS, fields,
              ["height_m"])
    coast(source, out)


if __name__ == "__main__":
    build(*inputs("buildings/estimated-heights"))
