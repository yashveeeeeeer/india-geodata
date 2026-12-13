"""Stream HeiGIT's OSM and Mapillary road surface extract into a coverage table and GeoParquet."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import pyogrio
import shapely

from india_release import manifest, table

FIELDS = ["country_iso_a3", "osm_id", "osm_type", "highway", "surface", "osm_surface_class",
          "pred_class", "combined_surface_osm_priority", "combined_surface_DL_priority",
          "osm_length", "predicted_length", "n_of_predictions_used", "DL_mean_timestamp"]
CLASS = "combined_surface_osm_priority"
GROUP = ["highway", "class_osm_first", "evidence"]
METRICS = ["rows", "with_length", "length_m", "conflicting_classes", "source_differences"]


def build(source, out):
    path = source / "heigit_ind_roadsurface_lines.gpkg"
    info = pyogrio.read_info(path)
    if (info["features"] != 13227509 or info["crs"] != "EPSG:4326"
            or info["geometry_type"] != "MultiLineString" or path.stat().st_size != 6067351552):
        raise ValueError("Verify HeiGIT edition")
    out.mkdir(parents=True, exist_ok=True)
    target = out / "classified-roads.parquet"
    chunks, written, invalid = [], 0, 0
    # The GeoParquet default CRS is OGC:CRS84 (longitude, latitude).
    geo = {"version": "1.0.0", "primary_column": "geometry",
           "columns": {"geometry": {"encoding": "WKB", "geometry_types": ["MultiLineString"]}}}
    with pyogrio.open_arrow(path, columns=FIELDS, return_fids=True, batch_size=65536,
                            use_pyarrow=True) as (meta, reader):
        schema = pa.schema([pa.field(f.name, f.type) for f in reader.schema if f.name != "geom"] +
                           [pa.field("class_osm_first", pa.string()), pa.field("geometry", pa.binary())], metadata={b"geo": json.dumps(geo).encode()})
        with pq.ParquetWriter(target, schema, compression="zstd") as writer:
            for i, batch in enumerate(reader):
                data = batch.select(["highway", "osm_surface_class", "pred_class", CLASS, "osm_length"]).to_pandas()
                osm, pred = data.osm_surface_class, data.pred_class
                combined = osm.fillna(pred)
                if (not pred.dropna().isin(["paved", "unpaved"]).all()
                        or not combined.dropna().isin(["paved", "unpaved"]).all()
                        or data.osm_length.dropna().lt(0).any()):
                    raise ValueError("Check class precedence, lengths or new source values")
                data["class_osm_first"] = combined.fillna("unknown")
                data["evidence"] = np.select([osm.notna(), pred.notna()], ["OSM", "Mapillary"], default="none")
                data["conflict"] = osm.notna() & pred.notna() & osm.ne(pred)
                data["diff"] = data.class_osm_first.ne(data[CLASS].fillna("unknown"))
                data["highway"] = data.highway.fillna("unspecified")
                part = data.groupby(GROUP).agg(rows=(CLASS, "size"), with_length=("osm_length", "count"),
                                               length_m=("osm_length", "sum"), conflicting_classes=("conflict", "sum"),
                                               source_differences=("diff", "sum"))
                chunks.append(part)
                label = pa.array(combined, type=pa.string(), from_pandas=True)
                selected = batch.append_column("class_osm_first", label).filter(pc.is_valid(label))
                if not selected.num_rows:
                    continue
                geom = selected["geom"]
                shapes = shapely.from_wkb(geom.to_numpy(zero_copy_only=False))
                if (shapely.get_type_id(shapes) != 5).any() or shapely.is_empty(shapes).any():
                    raise ValueError("Unexpected geometry")
                invalid += int((~shapely.is_valid(shapes)).sum())
                writer.write_batch(pa.RecordBatch.from_arrays(
                    [selected[n] for n in schema.names[:-1]] + [geom], schema=schema))
                written += len(selected)
                if i % 25 == 0:
                    print(i, written, invalid, flush=True)
    coverage = pd.concat(chunks).groupby(level=GROUP).sum().reset_index()
    summary = coverage.groupby(GROUP[1:])[METRICS].sum().reset_index()
    if (coverage.rows.sum() != info["features"] or pq.ParquetFile(target).metadata.num_rows != written
            or summary.loc[summary.evidence != "none", "rows"].sum() != written):
        raise ValueError("Incomplete road coverage")
    table(out / "coverage-by-highway.csv", coverage)
    table(out / "road-surface-summary.csv", summary)
    manifest(out, [path], dict(rows=info["features"], classified=written, unknown=info["features"]-written,
             invalid=invalid, groups=len(coverage), summary_rows=len(summary),
             missing_length=int(info["features"] - summary.with_length.sum()),
             conflicts=int(summary.conflicting_classes.sum()),
             source_differences=int(summary.source_differences.sum())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
