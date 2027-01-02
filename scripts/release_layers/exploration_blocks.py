"""Remove repeated exploration records without merging different reports."""
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import shapely as sh
import geopandas as gpd

from layers import country, csv, export, inputs


def build(source, out):
    raw = pq.read_table(source / "raw-exploration-blocks.parquet").drop(["bbox"]).to_pandas()
    # subid identifies a reported feature. The same ground can have several reports.
    assert len(raw) == 18231 and raw.subid.notna().all()
    unique = raw.drop_duplicates()
    assert len(unique) == 7338 and unique.subid.is_unique
    table = unique[["subid", "expid", "commodity", "exploration_stage",
                    "period_of_propecting_from", "period_of_propecting_to"]].copy()
    table.columns = ["block_record", "report_id", "commodity", "stage", "start_year", "end_year"]
    table["source_row"] = table.index + 1
    table["commodity"] = table.commodity.str.strip().replace("", pd.NA)
    for col in ["start_year", "end_year"]:
        table[col] = pd.to_numeric(table[col], errors="coerce").astype("Int64")
    clear = (~table.start_year.between(1900, 2026) | ~table.end_year.between(1900, 2026)
             | table.end_year.lt(table.start_year)).fillna(True)
    table["year_unclear"] = clear
    table.loc[clear, ["start_year", "end_year"]] = pd.NA
    shapes = sh.from_wkb(unique.geometry.to_numpy())
    assert sh.is_valid(shapes).all() and not sh.is_empty(shapes).any()
    outline = country()
    table["extent"] = np.select([sh.covers(outline, shapes), sh.intersects(outline, shapes)],
                                ["inside", "crosses_outline"], default="outside")
    records = gpd.GeoDataFrame(table, geometry=shapes, crs=4326)
    rows = raw[["subid"]].rename(columns={"subid": "block_record"})
    rows.insert(0, "input_row", rows.index + 1)
    csv(out, "exploration-blocks-index", rows.merge(table, how="left", validate="m:1"))
    export(out, "exploration-blocks", records.loc[records.extent != "outside"])


if __name__ == "__main__":
    build(*inputs("environment/exploration-blocks"))
