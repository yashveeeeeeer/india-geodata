"""Make SAGE India V5 points and candidate votes directly joinable by station_id."""
import argparse
import json
from pathlib import Path

import duckdb
import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.parquet as pq


def build(source, out):
    out.mkdir(parents=True, exist_ok=True)
    points = gpd.read_parquet(source / 'sage-india-geometries-v5.parquet').to_crs(4326)
    keys = ['NAME1','NAME2','NAME3','NAME3_b','NAME3_c','year']
    assert not points.duplicated(keys).any()
    points.insert(0, 'station_id', np.arange(1, len(points)+1))
    station_keys = pd.DataFrame(points[['station_id']+keys])
    con = duckdb.connect()
    con.execute("SET memory_limit='3GB'")
    con.register('station_keys', station_keys)
    source_path = str((source / 'sage-india-returns-v5.parquet').resolve()).replace("'", "''")
    target = str((out / 'candidate-votes.parquet').resolve()).replace("'", "''")
    join = ' AND '.join(f'r."{key}" IS NOT DISTINCT FROM s."{key}"' for key in keys)
    con.execute(f"COPY (SELECT s.station_id, r.* FROM read_parquet('{source_path}') r LEFT JOIN station_keys s ON {join}) TO '{target}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    con.execute(f"CREATE VIEW votes AS SELECT * FROM read_parquet('{target}')")
    assert con.execute('SELECT count(*) FROM votes WHERE station_id IS NULL').fetchone()[0] == 0
    source_rows = pq.ParquetFile(source/'sage-india-returns-v5.parquet').metadata.num_rows
    assert con.execute('SELECT count(*) FROM votes').fetchone()[0] == source_rows
    summary = con.execute("""
      WITH totals AS (
        SELECT station_id, count(*) candidate_rows, sum(votes) sum_votes,
          min(total_votes) reported_total_min, max(total_votes) reported_total_max,
          count(*) FILTER (WHERE votes IS NULL OR votes < 0) invalid_vote_rows,
          min(latitude) min_lat, max(latitude) max_lat,
          min(longitude) min_lon, max(longitude) max_lon
        FROM votes GROUP BY station_id
      ), eligible AS (
        SELECT *, max(votes) OVER (PARTITION BY station_id) top_votes
        FROM votes WHERE lower(trim(coalesce(candidate,''))) NOT IN ('nota','none of the above')
          AND lower(trim(coalesce(party,''))) NOT IN ('nota','none of the above')
      ), leaders AS (
        SELECT station_id, count(*) top_candidate_count, min(candidate) candidate,
          min(party) party, max(votes) top_votes
        FROM eligible WHERE votes=top_votes GROUP BY station_id
      )
      SELECT t.*, l.top_candidate_count,
        CASE WHEN l.top_candidate_count=1 AND t.invalid_vote_rows=0 AND l.top_votes>0 THEN l.candidate END leading_candidate,
        CASE WHEN l.top_candidate_count=1 AND t.invalid_vote_rows=0 AND l.top_votes>0 THEN l.party END leading_party,
        l.top_votes
      FROM totals t LEFT JOIN leaders l USING(station_id)
    """).df()
    con.close()
    points = points.merge(summary, on='station_id', validate='one_to_one')
    has_geometry = points.geometry.notna() & ~points.geometry.is_empty
    assert points.loc[has_geometry].geometry.geom_type.eq('Point').all()
    valid = has_geometry & points.geometry.is_valid
    x, y = points.geometry.x, points.geometry.y
    valid &= x.between(60,100) & y.between(0,40)
    coordinate_match = (x-points.min_lon).abs().lt(1e-6) & (y-points.min_lat).abs().lt(1e-6)
    consistent = points.min_lon.eq(points.max_lon) & points.min_lat.eq(points.max_lat)
    accepted = valid & coordinate_match & consistent
    points['location_status'] = np.where(accepted, 'source point and coordinates agree',
        np.where(~has_geometry, 'source location missing', 'source coordinates require review'))
    points['vote_total_matches'] = points.sum_votes.eq(points.reported_total_min) & points.reported_total_min.eq(points.reported_total_max)
    mapped = points.loc[accepted].copy()
    # These are polling-station leading candidates, not constituency winners.
    mapped.to_parquet(out/'polling-stations.parquet', compression='zstd')
    gpkg = out/'polling-stations.gpkg'
    if gpkg.exists():
        gpkg.unlink()
    mapped.to_file(gpkg, layer='polling_stations', driver='GPKG', index=False)
    pd.DataFrame(points.loc[~accepted].drop(columns='geometry')).to_csv(out/'unlocated-stations.csv', index=False)
    check = gpd.read_file(gpkg, layer='polling_stations')
    assert len(check) == len(mapped) and check.station_id.is_unique and check.geometry.is_valid.all()
    assert check.crs.to_epsg() == 4326
    report = dict(collection='sage', source_candidate_rows=source_rows, total_stations=len(points),
        mapped_stations=int(accepted.sum()), missing_locations=int((~has_geometry).sum()),
        rejected_coordinates=int((has_geometry & ~accepted).sum()),
        invalid_output_geometries=0, crs='EPSG:4326',
        stations_with_invalid_votes=int((points.invalid_vote_rows>0).sum()),
        stations_with_top_vote_ties=int((points.top_candidate_count>1).sum()),
        stations_with_inconsistent_reported_totals=int((~points.vote_total_matches).sum()),
        join_key='station_id; assigned from original geometry row order, starting at 1')
    (out/'audit.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(report, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, default=Path('.cache/electoral-results/sage'))
    parser.add_argument('--output', type=Path, default=Path('.cache/electoral-gis/sage'))
    args = parser.parse_args()
    build(args.source_dir, args.output)
