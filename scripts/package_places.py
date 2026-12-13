"""Create attributed state GeoParquet, category GeoJSON and count tables."""
import argparse
import html
import json
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import duckdb

from india_release import gis, points, table

FEATURED = {"bank_or_credit_union", "atm", "pharmacy_and_drug_store", "gas_station",
            "restaurant", "hotel", "hospital", "government_office", "historic_site"}


def credits(archive, source):
    for name in ["apache.txt", "CDLA-Permissive-2.0.txt", "cc0.txt"]:
        archive.write(source / name, "terms/" + name)
    fs = (source / "fs.txt").read_text(encoding="utf-8")
    paragraphs = [html.unescape(re.sub("<[^>]+>", "", m)).strip()
                  for m in re.findall(r"<mark[^>]*>(.*?)</mark>", fs, re.S)]
    if len(paragraphs) != 12 or not any("Foursquare Labs" in s for s in paragraphs):
        raise ValueError("Review updated Foursquare notice")
    archive.writestr("terms/NOTICE.txt", "\n\n".join(paragraphs) + "\n")
    archive.writestr("CREDITS.txt", """Overture Maps Foundation Places, release 2026-11-18.0.
https://docs.overturemaps.org/attribution/#places
CDLA Permissive 2.0 applies to data from Meta, Microsoft, PinMeTo, Krick,
RenderSEO, DAC, BrightQuery, Birdeye, Uberall, OpenTravel Alliance and Overture.
AllThePlaces data is available under CC0 1.0.
Foursquare data copyright 2024 Foursquare Labs, Inc. All rights reserved.
Overture transformed the data to the Overture schema on 2026-03-18.
See terms/NOTICE.txt and terms/apache.txt for the Foursquare notice and Apache 2.0.
Source notice https://opensource.foursquare.com/places-notice-txt/

India Geodata filtered points to the India outline, selected fields, flattened
source and licence arrays, added spatial state codes and generated new formats.
Credit DataMeet Maps (SOI variant, CC BY 4.0) and Local Government Directory
(state reference). Files may include duplicates and inactive locations.
Confidence refers to evidence for existence. It does not establish opening status.
""")


def group(category):
    if category in FEATURED:
        return category
    return next(k for k in ["a-b", "c-d", "e-g", "h-l", "m-p", "q-s", "t-z"]
                if k[0] <= category[0] <= k[-1])


def web_counts(counts, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    regions = {}
    categories = {}
    for r in counts.itertuples():
        region = regions.setdefault(r.region, {"name": r.state.title(), "counts": {}})
        region["counts"][r.kind] = [r.records, r.higher_confidence]
        categories[r.kind] = r.archive
    path.write_text(json.dumps(dict(regions=regions, categories=categories),
                               separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")


def build(source, work, out):
    out.mkdir(parents=True, exist_ok=True)
    db = duckdb.connect(config={"threads": 3, "memory_limit": "2GB"})
    db.read_parquet(str(work / "india-*.parquet")).create_view("p")
    db.execute("""CREATE VIEW places AS SELECT *, coalesce(state_lgd,'00') AS region,
                  coalesce(basic_category,'unclassified') AS kind FROM p""")
    counts = db.execute("""SELECT region, coalesce(state_name,'Unassigned') AS state, kind,
                   count(*) AS records, count(*) FILTER (WHERE confidence >= 0.8) AS higher_confidence
                   FROM places GROUP BY ALL ORDER BY region, kind""").fetchdf()
    counts["archive"] = counts.kind.map(group)
    table(out / "places-counts.csv", counts)
    web_counts(counts, Path("docs/places/counts.json"))
    groups = counts.groupby("kind").records.sum()
    if not counts.records.sum() == 4756016 or len(groups) != 264:
        raise ValueError("Unexpected scope")
    for region, part in counts.groupby("region"):
        frame = db.execute("SELECT * EXCLUDE(region,kind) FROM places WHERE region=? ORDER BY id",
                           [region]).fetchdf()
        if len(frame) != part.records.sum():
            raise ValueError(region)
        path = work / f"places-{region}.parquet"
        gis(path, points(frame))
        with ZipFile(out / f"places-{region}.zip", "w", ZIP_DEFLATED, compresslevel=2) as archive:
            credits(archive, source)
            archive.write(path, path.name)
        print("state", region, len(frame), flush=True)
    # Bucket by category once, so no archive requires repeated scans of the country.
    db.execute("""COPY (SELECT * EXCLUDE(region) FROM places)
                   TO ? (FORMAT parquet, PARTITION_BY (kind), COMPRESSION zstd, OVERWRITE_OR_IGNORE)""",
               [str(work / "category")])
    for name, part in counts.groupby("archive"):
        with ZipFile(out / f"categories-{name}.zip", "w", ZIP_DEFLATED, compresslevel=3) as archive:
            credits(archive, source)
            for kind in sorted(part.kind.unique()):
                pattern = str(work / "category" / ("kind=" + kind) / "*.parquet")
                rows = db.execute("""
                    SELECT to_json({'type':'Feature','geometry':{'type':'Point',
                        'coordinates':[longitude,latitude]},
                        'properties':{'id':id,'name':"name",'basic_category':basic_category,
                        'category':category,'confidence':confidence,'operating_status':operating_status,
                        'sources':sources,'licenses':licenses,'state_lgd':state_lgd,'state_name':state_name}})
                    FROM read_parquet(?, hive_partitioning=false) ORDER BY id
                """, [pattern])
                total = 0
                with archive.open(kind + ".geojson", "w") as dest:
                    dest.write(b'{"type":"FeatureCollection","features":[')
                    while batch := rows.fetchmany(10000):
                        if total:
                            dest.write(b",")
                        dest.write(",".join(r[0] for r in batch).encode())
                        total += len(batch)
                    dest.write(b"]}")
                if total != groups[kind]:
                    raise ValueError(kind)
        print("archive", name, int(part.records.sum()), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ["source", "work", "out"]:
        parser.add_argument(arg, type=Path)
    build(**vars(parser.parse_args()))
