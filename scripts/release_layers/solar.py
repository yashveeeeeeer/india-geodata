"""Separate the VEDAS footprints by edition and measure their union in each district."""
import numpy as np
import pandas as pd
import shapely as sh
import geopandas as gpd

from layers import country, csv, districts, export, inputs, locate, polygons, read_layer


def process(source, out, year, areas, outline):
    raw = read_layer(source / f"raw-solar-{year}.parquet", ["id", "scode"])
    raw["source_row"] = np.arange(len(raw)) + 1
    repaired = polygons(raw)
    assert len(raw) == len(repaired) == {2018: 1669, 2023: 2817}[year]
    assert repaired.repaired.sum() == {2018: 15, 2023: 25}[year]
    assert np.allclose(raw.to_crs(6933).area, repaired.to_crs(6933).area, rtol=1e-8, atol=.001)
    shapes, parent = sh.get_parts(repaired.geometry.to_numpy(), return_index=True)
    parts = repaired.iloc[parent].reset_index(drop=True).copy()
    parts.geometry = shapes
    parts["part"] = parts.groupby("source_row").cumcount() + 1
    parts["edition"] = year
    parts["part_key"] = (str(year) + "-" + parts.source_row.astype(str) + "-" + parts.part.astype(str))
    parts = parts.rename(columns={"id": "source_id", "scode": "source_state"})
    # A source ID can repeat. Only identical polygons within an edition are repeats.
    normalized = pd.Series(sh.to_wkb(sh.normalize(shapes)))
    parts["kept_key"] = parts.groupby(normalized, sort=False).part_key.transform("first")
    parts["duplicate"] = parts.kept_key != parts.part_key
    pts = sh.point_on_surface(shapes)
    reference = locate(pts, areas)
    parts["point_state_lgd"] = pd.array(reference // 10000, dtype="Int64")
    parts["point_dist_lgd"] = pd.array(reference % 10000, dtype="Int64")
    parts.loc[reference == 0, ["point_state_lgd", "point_dist_lgd"]] = pd.NA
    parts["state_differs"] = parts.point_state_lgd.ne(parts.source_state.astype(int))
    parts["inside_outline"] = sh.contains(outline, pts)
    parts["area_ha"] = parts.to_crs(6933).area / 10000
    assert parts.area_ha.gt(0).all() and parts.part_key.is_unique
    kept = parts.loc[parts.inside_outline & ~parts.duplicate].copy()
    assert kept.duplicate.sum() == 0 and kept.geometry.is_unique
    print(year, "parts", len(parts), "duplicates", parts.duplicate.sum(), "outside", (~parts.inside_outline).sum(),
          "different", kept.state_differs.sum(), "no district", kept.point_state_lgd.isna().sum())
    assert parts.duplicate.sum() == {2018: 0, 2023: 3}[year]
    assert len(kept) == {2018: 2734, 2023: 4528}[year]
    export(out, f"solar-{year}", kept.drop(columns=["duplicate", "kept_key", "inside_outline"]))

    projected = kept.to_crs(6933).geometry.to_numpy()
    districts_m = areas.to_crs(6933)
    d, f = sh.STRtree(projected).query(districts_m.geometry.to_numpy(), predicate="intersects")
    results = []
    for index in np.unique(d):
        district = districts_m.iloc[index]
        # Dissolve first, then clip. A cross-border footprint contributes to both districts by area.
        fragments = projected[f[d == index]]
        area = district.geometry.intersection(sh.union_all(fragments)).area / 10000
        if area > 0:
            results.append((year, district.state_lgd, district.dist_lgd, district.stname, district.dtname, area))
    assert abs(sh.union_all(projected).area / 10000 - sum(row[-1] for row in results)) < .001
    print(year, "union ha", sh.union_all(projected).area / 10000,
          "districts", len(results), "district ha", sum(row[-1] for row in results))
    return parts.drop(columns="geometry"), results


def build(source, out):
    areas, outline = districts(source), country()
    notes, totals = [], []
    for year in [2018, 2023]:
        index, rows = process(source, out, year, areas, outline)
        notes.append(index)
        totals.extend(rows)
    csv(out, "solar-parts", pd.concat(notes, ignore_index=True))
    table = pd.DataFrame(totals, columns=["edition", "state_lgd", "dist_lgd", "state", "district", "detected_ha"])
    assert not table.duplicated(["edition", "dist_lgd"]).any()
    csv(out, "solar-by-district", table.sort_values(["edition", "state_lgd", "dist_lgd"]))


if __name__ == "__main__":
    build(*inputs("energy/solar-footprints"))
