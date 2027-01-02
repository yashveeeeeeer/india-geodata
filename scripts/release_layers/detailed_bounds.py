"""Confirm whole polygons against more detailed state and district boundaries."""
import tempfile
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely as sh

import map_parts
from layers import csv, locate, polygons
from map_parts import batches
from point_index import boundaries


def recover(source, out, stem, number, columns, fields, labels, expected=None):
    # A small-scale national outline can omit features near the coast.
    # Check whole footprints against the state and district layers.
    outline, districts, states = boundaries(source)
    audit = pd.read_csv(out / f"cleaned-{stem}-index.csv")
    outside = audit.loc[audit.status.eq("outside_outline")]
    recovered = []
    for entry in outside.itertuples():
        name = entry.source_file
        total = 0
        for _, raw in batches([source / name], columns):
            shapes = sh.from_wkb(raw.geometry.to_numpy())
            candidates = sh.disjoint(outline, shapes)
            # A collapsed part may be the only part touching the outline.
            # Check invalid polygons near the edge before and after repair.
            if stem == "land-degradation":
                edge = ~sh.covers(outline, sh.envelope(shapes))
                candidates[edge] |= ~sh.is_valid(shapes[edge])
            if not candidates.any():
                continue
            frame, status = fields(name, raw)
            if "collapsed_parts" in frame:
                # The land degradation reader drops collapsed components.
                shapes = sh.from_wkb(raw.geometry.to_numpy())
            frame.insert(0, "source_row", raw.index + 1)
            frame.insert(0, "source_file", name)
            geo = gpd.GeoDataFrame(frame, geometry=shapes, crs=4326)
            geo = polygons(geo.loc[candidates & status.isna()])
            geo = geo.loc[sh.disjoint(outline, geo.geometry.to_numpy())].copy()
            total += len(geo)
            if geo.empty:
                continue
            pieces = geo.geometry.to_numpy()
            state_key = locate(pieces, states)
            district_key = locate(pieces, districts)
            keep = (state_key > 0) & (district_key // 10000 == state_key)
            if expected:
                keep &= state_key == expected[name[4:6]]
            geo["crosses_outline"] = False
            recovered.append(geo.loc[keep])
        assert total == entry.records, (name, total, entry.records)
    records = pd.concat(recovered, ignore_index=True)
    normalized = records.geometry.normalize().to_numpy()
    single = sh.get_num_geometries(normalized) == 1
    normalized[single] = sh.get_geometry(normalized[single], 0)
    keys = pd.Series(sh.to_wkb(normalized), index=records.index)
    count = records.groupby(keys)[labels].nunique(dropna=False)
    conflict = keys.isin(count.index[count.max(axis=1) > 1])
    records["status"] = "mapped"
    records.loc[keys.duplicated(), "status"] = "duplicate"
    records.loc[conflict, "status"] = "conflicting_labels"
    for (name, status), rows in records.groupby(["source_file", "status"]):
        src = audit.source_file.eq(name)
        audit.loc[src & audit.status.eq("outside_outline"), "records"] -= len(rows)
        audit.loc[len(audit)] = [name, status, len(rows), rows.repaired.sum() if status == "mapped" else 0, 0]
    result = records.loc[records.status.eq("mapped")].drop(columns="status")
    index = audit.groupby(["source_file", "status"], as_index=False).sum()
    assert index.records.ge(0).all()
    csv(out, stem + "-index", index)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "coast.parquet"
        result.to_parquet(path, index=False)
        map_parts.write_part(out, f"{stem}-{number:02}", Path(folder), [path], False)
