"""Build the geomorphology map from the pinned source files."""
import pandas as pd

from layers import inputs
from map_parts import inventory, text

COLUMNS = ["gid", "descriptio", "legend_sho"]


def fields(name, raw):
    status = pd.Series(pd.NA, index=raw.index, dtype="string")
    frame = pd.DataFrame({"gid": text(raw.gid), "landform": text(raw.descriptio),
                          "legend": text(raw.legend_sho)})
    status.loc[frame.landform.isna() & frame.legend.isna()] = "unlabelled"
    return frame, status


def build(source, out):
    paths = sorted(source.glob("raw-*.parquet"))
    assert len(paths) == 1
    inventory(paths, out, "geomorphology", COLUMNS, fields,
              ["landform", "legend"])


if __name__ == "__main__":
    build(*inputs("environment/geomorphology"))
