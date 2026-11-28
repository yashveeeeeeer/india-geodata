"""Export every published SAGE candidate-vote row to a joinable, compressed CSV."""
import argparse
import gzip
import hashlib
import json
import zipfile
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as csv
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_csv(source, output):
    """Compare all typed CSV cells against Parquet, including nulls and empty strings."""
    parquet = pq.ParquetFile(source)
    options = csv.ConvertOptions(column_types=parquet.schema_arrow, null_values=[''],
                                 strings_can_be_null=True, quoted_strings_can_be_null=False)
    checked = 0
    with gzip.open(output, 'rb') as stream:
        reader = csv.open_csv(stream, convert_options=options,
                              read_options=csv.ReadOptions(block_size=8 * 1024 * 1024),
                              parse_options=csv.ParseOptions(newlines_in_values=True))
        assert reader.schema.names == parquet.schema_arrow.names, 'CSV columns changed'
        actual = None
        for expected in parquet.iter_batches(batch_size=65536):
            offset = 0
            while offset < expected.num_rows:
                if actual is None or actual.num_rows == 0:
                    actual = reader.read_next_batch()
                count = min(actual.num_rows, expected.num_rows - offset)
                left, right = expected.slice(offset, count), actual.slice(0, count)
                for field, a, b in zip(parquet.schema_arrow, left.columns, right.columns):
                    equal = pc.fill_null(pc.equal(a, b), False)
                    if pa.types.is_floating(field.type):
                        equal = pc.or_(equal, pc.fill_null(pc.and_(pc.is_nan(a), pc.is_nan(b)), False))
                    equal = pc.or_(equal, pc.and_(pc.is_null(a), pc.is_null(b)))
                    assert pc.all(equal).as_py(), f'CSV value changed in {field.name} near row {checked + 1}'
                checked += count
                offset += count
                actual = actual.slice(count)
        assert actual is None or actual.num_rows == 0, 'CSV has extra rows'
        assert next(iter(reader), None) is None, 'CSV has extra batches'
    assert checked == parquet.metadata.num_rows
    return checked


def export_csv(source, output):
    parquet = pq.ParquetFile(source)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0, compresslevel=6) as compressed:
        with csv.CSVWriter(compressed, parquet.schema_arrow) as writer:
            for batch in parquet.iter_batches(batch_size=65536):
                writer.write_batch(batch)
    return verify_csv(source, output)


def build(source, archive_path, output_dir):
    metadata = json.loads((ROOT / 'data/electoral/results/sage/metadata.json').read_text(encoding='utf-8'))
    gis = next(file for file in metadata['files'] if file['id'] == 'sage-gis')
    assert sha(archive_path) == gis['sha256'], 'GIS archive differs from the published package'
    with zipfile.ZipFile(archive_path) as archive:
        checksums = dict(line.split('  ', 1)[::-1] for line in archive.read('SHA256SUMS').decode().splitlines())
        assert sha(source) == checksums['candidate-votes.parquet'], 'Candidate table differs from the published GIS package'
        audit = json.loads(archive.read('audit.json'))
    output = output_dir / 'sage-india-candidate-votes-2019.csv.gz'
    rows = export_csv(source, output)
    assert rows == audit['source_candidate_rows']
    station_ids = pq.read_table(source, columns=['station_id']).column(0)
    assert station_ids.null_count == 0
    station_count = pc.count_distinct(station_ids).as_py()
    assert station_count == audit['total_stations']
    schema = pq.ParquetFile(source).schema_arrow
    report = dict(collection='sage', source_package=dict(url=gis['download_url'], sha256=gis['sha256']),
                  input=dict(filename='candidate-votes.parquet', sha256=checksums['candidate-votes.parquet']),
                  csv=dict(filename=output.name, bytes=output.stat().st_size, sha256=sha(output)),
                  candidate_vote_rows=rows, stations=station_count,
                  located_stations=audit['mapped_stations'], unlocated_stations=audit['missing_locations'],
                  columns=[dict(name=f.name, type=str(f.type)) for f in schema],
                  encoding='UTF-8', compression='gzip', null_encoding='Unquoted empty field; quoted empty strings remain strings.',
                  join_key='station_id, matching polling-stations.gpkg and polling-stations.parquet in the existing GIS package',
                  validation=dict(all_rows_and_cells_roundtrip_equal=True, station_ids_complete=True,
                                  input_matches_published_gis_checksum=True))
    (output_dir / 'csv-audit.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: report[k] for k in ['csv', 'candidate_vote_rows', 'stations', 'located_stations']}), flush=True)
    return report


def register(report, tag, checked_on):
    directory = ROOT / 'data/electoral/results/sage'
    metadata = json.loads((directory / 'metadata.json').read_text(encoding='utf-8'))
    base = 'https://github.com/yashveeeeeeer/india-geodata'
    file = dict(id='sage-csv', filename=report['csv']['filename'],
                label='All polling-station candidate votes -- CSV',
                description='All candidate votes, including stations without coordinates. Join GIS points by station_id.',
                coverage_note=f"{report['candidate_vote_rows']:,} candidate-vote rows. Includes stations without coordinates.",
                download_kind='CSV results', table_role='candidate_votes_csv', derived=True,
                election_type='Lok Sabha', edition='2019', region='India', format='csv.gz',
                coordinate_system='EPSG:4326', row_count=report['candidate_vote_rows'],
                row_unit='candidate per polling station', station_count=report['stations'],
                located_station_count=report['located_stations'], columns=[c['name'] for c in report['columns']],
                join_key='station_id', encoding=report['encoding'], null_encoding=report['null_encoding'],
                size_bytes=report['csv']['bytes'], size=f"{report['csv']['bytes'] / 1048576:.1f} MB",
                sha256=report['csv']['sha256'], storage='release', release_tag=tag,
                download_url=f"{base}/releases/download/{tag}/{report['csv']['filename']}",
                source_url=report['source_package']['url'], terms_url=metadata['license']['url'], checked_on=checked_on)
    files = [f for f in metadata['files'] if f['id'] != 'sage-csv']
    files.insert(1, file)
    metadata.update(files=files, formats=list(dict.fromkeys(['csv.gz'] + metadata['formats'])),
                    description='Lok Sabha 2019 candidate votes in CSV, with polling-station locations available as GIS points.',
                    guide_label='Choose CSV or GIS', checked_on=checked_on,
                    join_guidance='Join the CSV to GIS points using station_id. Join original Parquet returns to station geometries using country, year, NAME1, NAME2, NAME3, NAME3_b and NAME3_c, matching null keys explicitly. Reproject original EPSG:3857 geometry before combining with WGS84 layers. Check geocoding method and missingness.')
    documents = {'metadata.json': metadata, 'csv-audit.json': report,
                 'manifest.json': dict(checked_on=checked_on, release_tag=metadata['storage']['release_tag'], files=files)}
    for name, document in documents.items():
        (directory / name).write_text(json.dumps(document, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (directory / 'SHA256SUMS').write_text(''.join(f"{f['sha256']}  {f['filename']}\n" for f in files), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=Path('.cache/electoral-gis/sage/candidate-votes.parquet'))
    parser.add_argument('--gis-archive', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, default=Path('.cache/sage-csv-release-2026-11-29'))
    parser.add_argument('--register', action='store_true', help='Update the canonical CSV metadata after validation')
    parser.add_argument('--release-tag', default='electoral-sage-csv-2026-11-29')
    parser.add_argument('--checked-on', default='2026-11-29')
    args = parser.parse_args()
    report = build(args.input, args.gis_archive, args.output_dir)
    if args.register:
        register(report, args.release_tag, args.checked_on)
