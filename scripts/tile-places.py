"""Build low-zoom density bins and a complete z12 places layer in PMTiles."""
import argparse
import gzip
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

import duckdb
from pmtiles import writer
from pmtiles.reader import MmapSource, Reader
from pmtiles.tile import Compression, TileType, zxy_to_tileid

from india_release import manifest
from package_places import credits


def make_tiles(db, target):
    db.execute("""CREATE TEMP TABLE xy AS
        SELECT floor((longitude+180)/360*16777216)::INT AS x,
               floor((1-asinh(tan(radians(latitude)))/pi())*8388608)::INT AS y,
               id, name, basic_category, confidence, operating_status
        FROM places ORDER BY x >> 12, y >> 12""")
    with writer.write(str(target)) as archive:
        for zoom in range(4, 13):
            shift = 24 - zoom
            if zoom == 12:
                query = """SELECT x >> 12 AS tx, y >> 12 AS ty,
                    {'id':id,'name':"name",'category':basic_category,
                     'confidence':round(confidence,4),'status':operating_status,
                     'geom':ST_Point(x % 4096, y % 4096)} AS feature FROM xy"""
                layer = "places"
            else:
                query = f"""SELECT bx >> 3 AS tx, by_ >> 3 AS ty,
                    {{'records':count(*)::INT, 'geom':ST_Point(256+512*(bx%8),256+512*(by_%8))}} AS feature
                    FROM (SELECT x >> {shift-3} AS bx, y >> {shift-3} AS by_ FROM xy)
                    GROUP BY bx, by_"""
                layer = "density"
            # Bound the number of active MVT encoders, particularly in dense urban areas.
            step = 8 if zoom >= 11 else 32
            n = 0
            for start in range(int(248/360*2**zoom), int(278/360*2**zoom)+1, step):
                tiles = db.execute(f"""SELECT tx,ty,ST_AsMVT(feature,'{layer}',4096,'geom'),count(*)
                    FROM ({query}) WHERE tx >= ? AND tx < ? GROUP BY tx,ty""",
                                   [start, start+step]).fetchall()
                for x, y, tile, amount in tiles:
                    archive.write_tile(zxy_to_tileid(zoom, x, y), gzip.compress(tile, 2, mtime=0))
                    n += amount
            print(zoom, n, flush=True)
            if zoom == 12 and n != 4756016:
                raise ValueError(n)
        archive.finalize(dict(tile_type=TileType.MVT, tile_compression=Compression.GZIP,
                              min_lon_e7=680000000, min_lat_e7=60000000, max_lon_e7=980000000,
                              max_lat_e7=380000000, center_zoom=5),
                         dict(name="Overture Places India", attribution="Overture Maps Foundation and contributors",
                              vector_layers=[dict(id="density", minzoom=4, maxzoom=11,
                                                  fields={"records": "Number"}),
                                             dict(id="places", minzoom=12, maxzoom=12,
                                                  fields={"id": "String", "name": "String",
                                                          "category": "String", "confidence": "Number",
                                                          "status": "String"})]))
    with target.open("rb") as stream:
        reader = Reader(MmapSource(stream))
        if reader.header()["max_zoom"] != 12 or not gzip.decompress(reader.get(4, 11, 6)):
            raise ValueError("Invalid tileset")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "work", "out"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    db = duckdb.connect(config={"threads": 3, "memory_limit": "2500MB"})
    db.execute("INSTALL spatial; LOAD spatial")
    db.read_parquet(str(args.work / "india-*.parquet")).create_view("places")
    path = args.work / "places.pmtiles"
    make_tiles(db, path)
    with ZipFile(args.out / "places-pmtiles.zip", "w", ZIP_STORED) as archive:
        credits(archive, args.source)
        archive.write(path, path.name)
    stats = db.execute("""
        SELECT count(*), count(state_lgd), count(distinct basic_category),
               count(*) FILTER (WHERE basic_category IS NULL), count(*) FILTER (WHERE confidence >= 0.8)
        FROM places""").fetchone()
    if stats != (4756016, 4752656, 263, 201459, 1119552):
        raise ValueError(stats)
    manifest(args.out, [args.source / n for n in ("part12.parquet", "part14.parquet", "LGD_States.parquet")],
             dict(records=4756016, state_matched=4752656, basic_categories=263, unclassified=201459,
                  confidence_at_least_08=1119552))
