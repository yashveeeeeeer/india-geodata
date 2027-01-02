"""Build the forest types map from the pinned source files."""
import pandas as pd

from layers import inputs
from map_parts import inventory, text

COLUMNS = ["objectid", "classcode", "class_names", "gridid"]


def fields(name, raw):
    status = pd.Series(pd.NA, index=raw.index, dtype="string")
    frame = pd.DataFrame({"source_id": text(raw.objectid), "grid_id": text(raw.gridid),
                          "class_code": text(raw.classcode), "forest_type": text(raw.class_names)})
    status.loc[frame.forest_type.isna() | frame.class_code.isna()] = "incomplete_class"
    return frame, status


def build(source, out):
    paths = sorted(source.glob("raw-*.parquet"))
    assert len(paths) == 1
    inventory(paths, out, "forest-types", COLUMNS, fields,
              ["class_code", "forest_type"])


if __name__ == "__main__":
    build(*inputs("environment/forest-types"))
