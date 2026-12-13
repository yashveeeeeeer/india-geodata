"""Extract Overture places from the two STAC partitions intersecting the India outline."""
import argparse
from pathlib import Path

import duckdb
import geopandas as gpd
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import shapely

from india_release import digest, outline

EXPECTED = {
    "part12.parquet": "8a7fe01f746b4d7aa0d0d44e1b161905e20f14da17fe7f071e34989a88a63c2d",
    "part14.parquet": "3a42d99c4f3f261f8374bc6d7dcb8e901da34c3b397afc504eb7d9bf8abcf6ba",
    "LGD_States.parquet": "68f2c83096077de5290dc3762b852a0dc7d267e79de4a18aabbe93677fdeb417",
}


def prepare(source, work):
    for name, expected in EXPECTED.items():
        if digest(source / name) != expected:
            raise ValueError(f"Wrong source edition for {name}")
    country = outline()
    states = gpd.read_parquet(source / "LGD_States.parquet").to_crs(4326).sort_values("State_LGD")
    states.geometry = states.geometry.make_valid()
    if len(states) != 36 or not states.State_LGD.is_unique:
        raise ValueError("Incomplete LGD state layer")
    regions = states.geometry.to_numpy()
    shapely.prepare(regions)
    tree = shapely.STRtree(regions)
    db = duckdb.connect(config={"threads": 4, "memory_limit": "2GB"})
    work.mkdir(parents=True, exist_ok=True)
    for part in (12, 14):
        # Select only map fields. Keep source credits, omit phones, email and street addresses.
        stream = db.execute("""
            SELECT id, names."primary" as name, basic_category, taxonomy."primary" as category,
                   confidence, operating_status,
                   array_to_string(list_sort(list_distinct(list_transform(sources, lambda s: s.dataset))), '|') as sources,
                   array_to_string(list_sort(list_distinct(list_transform(sources, lambda s: s.license))), '|') as licenses,
                   ST_AsWKB(geometry) AS wkb
            FROM read_parquet(?) WHERE bbox.xmin BETWEEN 68 AND 98 AND bbox.ymin BETWEEN 6 AND 38
        """, [str(source / f"part{part}.parquet")]).to_arrow_reader(batch_size=125000)
        with pq.ParquetWriter(work / f"india-{part}.parquet", schema=pa.schema([
            (c, pa.float64() if c in ("confidence", "longitude", "latitude") else pa.string())
            for c in ["id", "name", "basic_category", "category", "confidence", "operating_status",
                      "sources", "licenses", "longitude", "latitude", "state_lgd", "state_name"]
        ]), compression="zstd") as writer:
            for batch in stream:
                df = batch.to_pandas()
                geom = shapely.from_wkb(df.pop("wkb").to_numpy())
                keep = shapely.intersects_xy(country, shapely.get_x(geom), shapely.get_y(geom))
                df, geom = df.loc[keep].reset_index(drop=True), geom[keep]
                if not len(df):
                    continue
                df["longitude"], df["latitude"] = shapely.get_x(geom), shapely.get_y(geom)
                # Do not assign ambiguous border points or unmatched islands by proximity.
                point, state = tree.query(geom)
                match = shapely.intersects(regions[state], geom[point])
                point, state = point[match], state[match]
                unique = np.bincount(point, minlength=len(df))[point] == 1
                lookup = states.iloc[state[unique]].set_index(point[unique])
                df["state_lgd"] = lookup.State_LGD.astype(str).str.zfill(2)
                df["state_name"] = lookup.STNAME
                writer.write_table(pa.Table.from_pandas(df, schema=writer.schema, preserve_index=False))
        print("Prepared", part, flush=True)
    db.read_parquet(str(work / "india-*.parquet")).create_view("places")
    count, ids, invalid = db.execute("""
        SELECT count(*), count(distinct id), count(*) FILTER (WHERE confidence NOT BETWEEN 0 AND 1)
        FROM places""").fetchone()
    if count != ids or invalid or count != 4756016:
        raise ValueError((count, ids, invalid))
    print(db.execute("select licenses, count(*) from places group by 1").fetchall())
    print(db.execute("select count(*),count(state_lgd),count(distinct basic_category) from places").fetchall())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    prepare(args.source, args.work)
