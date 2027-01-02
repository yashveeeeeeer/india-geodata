"""Keep Bhuvan groundwater map units separate from structural linework."""
import pandas as pd

from layers import inputs
from map_parts import inventory, text

COMMON = ["id", "sname", "SYM_CODE"]
LEGEND = ["LG_1", "LG_2", "LG_3A", "LG_3B", "LG_4", "LG_5A", "LG_5B", "LG_6A", "LG_6B",
          "LG_7A", "LG_7B", "LG_8A", "LG_8B", "LG_9", "LG_10", "LG_11", "LG_12A", "LG_12B", "LG_13"]


def fields(name, raw):
    frame = pd.DataFrame({"source_id": text(raw.id), "state_tag": text(raw.sname),
                          "symbol": text(raw.SYM_CODE)})
    status = pd.Series(pd.NA, index=raw.index, dtype="string")
    if "_STRU." in name:
        frame["structure"] = text(raw.STRU)
        labels = text(raw.SUB_STRU)
        frame["subtype"] = labels.str.replace("Fracure/", "Fracture/", regex=False).str.replace(
            "[#150;]", "-", regex=False)
        status.loc[frame.symbol.isna() & frame.structure.isna() & frame.subtype.isna()] = "unclassified"
    else:
        for key in LEGEND:
            # Units vary by state, even within a single source field.
            frame[key.lower()] = text(raw[key]).replace(r"^-+$", pd.NA, regex=True)
        status.loc[frame.symbol.isna()] = "missing_symbol"
    return frame, status


def build(source, out):
    units = sorted(source.glob("raw-*_LGEOM.*.parquet"))
    structures = sorted(source.glob("raw-*_STRU.parquet"))
    assert len(units) == 2 and len(structures) == 1
    inventory(units, out, "groundwater-prospects", COMMON + LEGEND, fields,
              ["symbol"] + [key.lower() for key in LEGEND])
    inventory(structures, out, "groundwater-structures", COMMON + ["STRU", "SUB_STRU"],
              fields, ["symbol", "structure", "subtype"], lines=True)


if __name__ == "__main__":
    build(*inputs("water/groundwater-prospects"))
