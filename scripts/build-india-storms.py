"""Build India-intersecting IBTrACS main tracks and a compact map preview."""
import argparse
import gzip
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

from india_release import digest, districts, gis, manifest, outline, points, table


def build(source, out, preview):
    if digest(source) != "adb2bc2c371428410d59d70566d30f248847ea2b5d6d6e068661b4181c173b58":
        raise ValueError("Use the pinned 10 December 2026 North Indian Ocean CSV")
    cols = ("SID NAME ISO_TIME SEASON BASIN SUBBASIN NATURE LAT LON WMO_WIND WMO_PRES "
            "WMO_AGENCY TRACK_TYPE NEWDELHI_GRADE NEWDELHI_WIND NEWDELHI_PRES IFLAG").split()
    raw = pd.read_csv(source, usecols=cols, skiprows=[1], skipinitialspace=True,
                      keep_default_na=False, na_values=[""], low_memory=False)
    raw = raw.loc[(raw.TRACK_TYPE == "main") & raw.SEASON.between(1980, 2025)]
    raw = raw.sort_values(["SID", "ISO_TIME"]).rename(columns={"LAT": "latitude", "LON": "longitude"})
    if raw.duplicated(["SID", "ISO_TIME"]).any() or raw[["latitude", "longitude"]].isna().any().any():
        raise ValueError("Duplicate time or missing point")
    country = outline()
    raw["inside"] = shapely.intersects_xy(country, raw.longitude, raw.latitude)
    rows = []
    for sid, group in raw.groupby("SID"):
        positions = group[["longitude", "latitude"]].values
        line = (shapely.Point(positions[0]) if (positions == positions[0]).all()
                else shapely.LineString(positions))
        if shapely.intersects(country, line):
            rows.append(dict(sid=sid, season=int(group.SEASON.iat[0]), name=group.NAME.iat[0],
                             start_utc=group.ISO_TIME.iat[0], end_utc=group.ISO_TIME.iat[-1],
                             fixes=len(group), inside_fixes=int(group.inside.sum()),
                             peak_wmo_kt=group.WMO_WIND.max(), geometry=line))
    tracks = gpd.GeoDataFrame(rows, crs=4326)
    observations = points(raw.loc[raw.SID.isin(tracks.sid)].copy())
    if len(tracks) != 275 or tracks.inside_fixes.gt(0).sum() != 266 or observations.inside.sum() != 2959:
        raise ValueError((len(tracks), tracks.inside_fixes.gt(0).sum(), observations.inside.sum()))
    tracks["shape"] = tracks.geom_type
    lines = tracks[tracks.geom_type == "LineString"]
    singles = tracks.loc[tracks.geom_type == "Point", "sid"].tolist()
    cross = tracks[["sid", "geometry"]].sjoin(districts(), predicate="intersects")
    cross = cross.drop(columns=["geometry", "index_right"]).sort_values(["sid", "district_id"])
    if cross.duplicated(["sid", "district_id"]).any():
        raise ValueError("Duplicate intersection")
    out.mkdir(exist_ok=True, parents=True)
    table(out / "observations.csv", observations.drop(columns="geometry"))
    table(out / "storm-summary.csv", tracks.drop(columns="geometry"))
    table(out / "district-intersections.csv", cross)
    gis(out / "observations.gpkg", observations)
    gis(out / "tracks.gpkg", lines)
    gis(out / "tracks.geojson.zip", lines)
    (out / "ibtracs-ni-source.csv.gz").write_bytes(gzip.compress(source.read_bytes(), mtime=0))
    # Preview coordinates retain all fixes. Only the backdrop is simplified.
    regions = cross.groupby("sid").district_2011.apply(list).to_dict()
    display = []
    for r in tracks.itertuples():
        display.append(dict(id=r.sid, name=r.name, year=r.season, start=r.start_utc[:10], end=r.end_utc[:10],
                            peak=int(r.peak_wmo_kt) if pd.notna(r.peak_wmo_kt) else None,
                            inside=r.inside_fixes, districts=regions.get(r.sid, []),
                            path=list(r.geometry.coords)))
    rings = [list(p.exterior.coords) for p in shapely.get_parts(country.simplify(0.033))
             if p.geom_type == "Polygon" and p.area > 0.00015]
    preview.parent.mkdir(parents=True, exist_ok=True)
    preview.write_text(json.dumps(dict(rings=rings, tracks=display), separators=(",", ":"),
                                  allow_nan=False) + "\n", encoding="utf-8")
    manifest(out, [source], dict(systems=len(tracks), lines=len(lines), observed_inside=266, point_only=singles, fixes=len(observations),
                                 fixes_inside=int(observations.inside.sum()), pairs=len(cross),
                                 districts=int(cross.district_id.nunique())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "out", "preview"):
        parser.add_argument(arg, type=Path)
    build(**vars(parser.parse_args()))
