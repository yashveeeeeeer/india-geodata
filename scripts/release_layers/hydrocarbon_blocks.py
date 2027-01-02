"""Keep the six DGH series distinct, including offshore polygons."""
import pandas as pd

from layers import csv, export, inputs, polygons, read_layer


def build(source, out):
    names = {"cbm_": "CBM", "help_": "HELP", "nomination_": "Nomination",
             "psc_": "PSC", "dsf_i-iii_": "DSF I-III",
             "producing_fields_dgh_ngdr.geojsonl": "Producing fields"}
    fields = ["id", "layer", "block_name", "blk_name", "cbm_block", "field_name",
              "dsf_name", "basin_name", "basin"]
    f = read_layer(source / "raw-hydrocarbon-blocks.parquet", fields)
    assert len(f) == 810 and f.id.is_unique and set(f.layer) == set(names)
    f.insert(0, "source_row", f.index + 1)
    for col in fields:
        f[col] = f[col].str.strip().replace(["", "-", "NA", "N/A", "NULL"], pd.NA)
    f["series"] = f.layer.map(names)
    f["name"] = f.block_name.fillna(f.blk_name).fillna(f.cbm_block)
    f.loc[f.series.eq("Producing fields"), "name"] = f.field_name
    f.loc[f.series.eq("DSF I-III"), "name"] = f.dsf_name
    f["basin"] = f.basin_name.fillna(f.basin)
    f = f[["source_row", "id", "series", "name", "basin", "geometry"]]
    before = f.to_crs(6933).area
    f = polygons(f)
    assert len(f) == 810 and f.repaired.sum() == 3
    assert f.geometry.normalize().is_unique
    assert ((f.to_crs(6933).area - before).abs() <= before * .01).all()
    csv(out, "hydrocarbon-blocks-index", f.drop(columns="geometry"))
    export(out, "hydrocarbon-blocks", f)


if __name__ == "__main__":
    build(*inputs("energy/hydrocarbon-blocks"))
