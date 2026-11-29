"""Validate and publish dated India power-grid and GHSL urban-centre extracts."""
import argparse
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyogrio
import shapely

ROOT = Path(__file__).resolve().parents[1]
SPECS = {
    'power': {
        'collection': 'energy-power-grid', 'category': 'energy', 'folder': 'power-grid',
        'title': 'Power Lines & Substations', 'prefix': 'osm-india-power-grid',
        'credit': 'OpenStreetMap contributors / Geofabrik', 'license': 'ODbL-1.0',
        'source_url': 'https://download.geofabrik.de/asia/india.html',
        'license_url': 'https://opendatacommons.org/licenses/odbl/1-0/',
        'note': 'Mapped power and minor distribution lines, cables and substations; OSM coverage is incomplete.',
        'description': 'Mapped power lines, minor distribution lines, cables and substations across India, with voltage and operator tags where available. Dated CSV and GIS downloads.',
        'citation': 'OpenStreetMap contributors, via dated Geofabrik India extracts. Derived power-grid database under ODbL 1.0. https://www.openstreetmap.org/copyright',
    },
    'urban': {
        'collection': 'urban-settlement-extents', 'category': 'urban', 'folder': 'settlement-extents',
        'title': 'Urban Settlement Extents', 'prefix': 'ghsl-india-urban-centres',
        'credit': 'European Commission, Joint Research Centre / GHSL', 'license': 'CC-BY-4.0',
        'source_url': 'https://human-settlement.emergency.copernicus.eu/download.php?ds=ucdb',
        'license_url': 'https://human-settlement.emergency.copernicus.eu/GHSLWeGenerateData.php',
        'note': '2025 urban centres of 50,000+ people; 1 km grid-derived extents. Statistics span different years.',
        'description': 'GHSL urban-centre polygons for India with population, area and linked thematic statistics. Reference year 2025, with dated CSV and GIS downloads.',
        'citation': 'Mari Rivero, I. et al. (2024). GHS-UCDB R2024A - GHS Urban Centre Database 2025. European Commission, Joint Research Centre. https://doi.org/10.2905/1a338be6-7eaf-480c-9664-3a8ade88cbcd. Version 1.2, India subset; reprojected and topology checked.',
    },
}


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def polygon_repair(geometry):
    """Repair in native metric coordinates only with negligible boundary/area change."""
    fixed = shapely.make_valid(geometry)
    if fixed.geom_type not in ('Polygon', 'MultiPolygon') or not fixed.is_valid:
        raise ValueError('Repair would discard non-polygon parts')
    if abs(fixed.area - geometry.area) > 0.01 or shapely.hausdorff_distance(fixed.boundary, geometry.boundary) > 0.01:
        raise ValueError('Repair changes the mapped boundary')
    return fixed


def polygonal(geometry):
    parts = [geometry] if geometry.geom_type == 'Polygon' else list(geometry.geoms)
    return shapely.MultiPolygon(parts)


def minor_line_overlaps(frame):
    """Find shared line segments, not crossings or shared endpoints."""
    minor = frame.loc[frame.power.eq('minor_line')].reset_index(drop=True)
    lines = frame.loc[frame.power.isin(('line','cable','minor_line'))].reset_index(drop=True)
    pairs = lines.sindex.query(minor.geometry, predicate='intersects')
    result = {}
    for left, right in zip(*pairs):
        a, b = minor.iloc[left], lines.iloc[right]
        if a.feature_id == b.feature_id:
            continue
        length = a.geometry.intersection(b.geometry).length
        if length > 0:
            result.setdefault(a.feature_id, []).append({
                'feature_id': b.feature_id, 'power': b.power,
                'exact_geometry': a.geometry.equals(b.geometry),
                'fully_covered': b.geometry.covers(a.geometry),
                'overlap_fraction': length / a.geometry.length})
    return result


def clean_power(frame, country):
    frame = frame.copy()
    shapely.prepare(country)
    assert frame.feature_id.is_unique, 'Duplicate OSM source IDs'
    excluded, rows = [], []
    for row in frame.to_dict('records'):
        geometry = row['geometry']
        identifier = row['feature_id']
        allowed = ('LineString', 'MultiLineString') if row['power'] in ('line', 'cable', 'minor_line') else ('Point', 'Polygon', 'MultiPolygon')
        if geometry is None or geometry.is_empty or not geometry.is_valid or geometry.geom_type not in allowed:
            excluded.append({'feature_id': identifier, 'reason': 'invalid_or_unsupported_geometry'})
            continue
        if not country.intersects(geometry):
            excluded.append({'feature_id': identifier, 'reason': 'outside_india_outline'})
            continue
        row['clipped_to_india'] = not country.covers(geometry)
        if row['clipped_to_india']:
            geometry = geometry.intersection(country)
            if geometry.geom_type == 'GeometryCollection':
                # Tangencies may add zero-dimensional pieces alongside real lines
                # or polygons. Retain the requested geometry dimension only.
                pieces = []
                for part in geometry.geoms:
                    if part.geom_type in allowed:
                        pieces.extend(part.geoms if part.geom_type.startswith('Multi') else [part])
                if pieces:
                    geometry = shapely.union_all(pieces)
        if geometry.geom_type not in allowed or geometry.is_empty:
            excluded.append({'feature_id': identifier, 'reason': 'boundary_touch_without_usable_geometry'})
            continue
        if geometry.geom_type in ('Polygon', 'MultiPolygon'):
            geometry = polygonal(geometry)
        if geometry.geom_type in ('LineString', 'MultiLineString'):
            geometry = shapely.MultiLineString([geometry]) if geometry.geom_type == 'LineString' else geometry
            layer = 'minor_distribution_lines' if row['power'] == 'minor_line' else 'power_lines'
        else:
            layer = 'substation_points' if geometry.geom_type == 'Point' else 'substation_polygons'
        row.update(geometry=geometry, layer=layer)
        rows.append(row)
    result = gpd.GeoDataFrame(rows, crs='EPSG:4326').sort_values('feature_id').reset_index(drop=True)
    result['source_aliases_json'] = '[]'
    # Reviewed in both dated PBFs: identical site footprints, matching site/operator
    # identity and compatible electrical tags. Keep the more informative source row.
    reviewed_sites = [('way/288035732', 'way/1370244829'),
                      ('way/1571896244', 'way/1572267187')]
    duplicate_indices = []
    by_id = {row.feature_id:i for i,row in result.iterrows()}
    for primary_id, duplicate_id in reviewed_sites:
        if primary_id not in by_id or duplicate_id not in by_id:
            continue
        a,b = by_id[primary_id],by_id[duplicate_id]
        primary, duplicate = result.loc[a],result.loc[b]
        if primary.layer != 'substation_polygons' or duplicate.layer != 'substation_polygons' or not primary.geometry.equals(duplicate.geometry):
            continue
        if any(primary.get(k,'') and duplicate.get(k,'') and primary[k] != duplicate[k]
               for k in ('operator','voltage','frequency','substation')):
            continue
        alias = {'feature_id':duplicate_id, 'tags':json.loads(duplicate.tags_json),
                 'osm_version':int(duplicate.osm_version), 'osm_updated_utc':duplicate.osm_updated_utc}
        result.at[a,'source_aliases_json'] = json.dumps([alias],ensure_ascii=False,sort_keys=True)
        duplicate_indices.append(b)
        excluded.append({'feature_id':duplicate_id,'reason':'verified_duplicate_substation_polygon',
                         'represented_by':primary_id,'original_tags':alias['tags']})
    result = result.drop(index=duplicate_indices).reset_index(drop=True)
    # A shared segment can mean duplicate mapping or distinct circuits. Without
    # independent evidence, withhold new minor-line candidates rather than
    # change the existing records or invent a merged/trimmed physical asset.
    minor_input = int(result.power.eq('minor_line').sum())
    overlaps = minor_line_overlaps(result) if minor_input else {}
    for identifier, matches in sorted(overlaps.items()):
        row = result.loc[result.feature_id.eq(identifier)].iloc[0]
        excluded.append({'feature_id': identifier, 'reason': 'minor_line_overlap_requires_review',
                         'overlaps': matches, 'original_tags': json.loads(row.tags_json)})
    result = result.loc[~result.feature_id.isin(overlaps)].reset_index(drop=True)
    # Identical physical shapes with different OSM IDs remain visible for review:
    # coincident circuits can carry different voltages or operators.
    report = {'input_features': len(frame), 'excluded_count': len(excluded),
              'published_features': len(result), 'published_duplicate_ids': int(result.feature_id.duplicated().sum()),
              'published_invalid_geometries': int((~result.is_valid).sum()),
              'coincident_geometry_rows': int(result.geometry.normalize().duplicated().sum()),
              'duplicate_substation_polygons_removed':len(duplicate_indices),
              'clipped_features': int(result.clipped_to_india.sum()),
              'layer_counts': {k: int(v) for k, v in result.layer.value_counts().items()},
              'missing_voltage': int(result.voltage.eq('').sum())}
    if minor_input:
        assert not minor_line_overlaps(result), 'A new minor line still shares a mapped line segment'
        report.update(minor_line_candidates_inside_india=minor_input, minor_overlap_candidates_withheld=len(overlaps),
                      published_minor_lines=int(result.power.eq('minor_line').sum()), published_minor_shared_segment_pairs=0)
    assert len(frame) == len(result) + len(excluded)
    assert result.is_valid.all() and result.feature_id.is_unique
    return result, report, excluded


def select_urban(source, work):
    with zipfile.ZipFile(source) as archive:
        candidates = [n for n in archive.namelist() if n.endswith('.gpkg')]
        assert len(candidates) == 1
        # Source filenames are flattened; archive paths cannot escape the work folder.
        path = work / Path(candidates[0]).name
        path.write_bytes(archive.read(candidates[0]))
        extras = {Path(n).name: archive.read(n) for n in archive.namelist() if n.endswith(('.txt', '.pdf'))}
    primary = 'GHSL_UCDB_THEME_GENERAL_CHARACTERISTICS_GLOBE_R2024A'
    all_centres = pyogrio.read_dataframe(path, layer=primary)
    frame = all_centres.loc[all_centres.GC_CNT_GAD_2025.eq('India')].copy()
    frame = frame.sort_values('ID_UC_G0').reset_index(drop=True)
    assert frame.ID_UC_G0.is_unique and frame.GC_CNT_UNN_2025.eq('India').all()
    original = frame.copy()
    frame['geometry_repaired'] = ~frame.is_valid
    repairs = []
    for i in frame.index[frame.geometry_repaired]:
        geometry = frame.at[i, 'geometry']
        fixed = polygon_repair(geometry)
        repairs.append({'ID_UC_G0': int(frame.at[i, 'ID_UC_G0']),
                        'reason': shapely.is_valid_reason(geometry),
                        'area_change_m2': abs(fixed.area - geometry.area),
                        'boundary_displacement_m': shapely.hausdorff_distance(fixed.boundary, geometry.boundary)})
        frame.at[i, 'geometry'] = fixed
    frame = frame.to_crs('EPSG:4326')
    frame.geometry = frame.geometry.map(polygonal)
    assert frame.is_valid.all() and not frame.geometry.is_empty.any()
    assert not frame.geometry.normalize().duplicated().any()
    tables, themes = {}, []
    for layer, geometry_type in pyogrio.list_layers(path):
        if layer == primary or not layer.startswith('GHSL_UCDB_THEME_'):
            continue
        theme = layer.removeprefix('GHSL_UCDB_THEME_').removesuffix('_GLOBE_R2024A').lower()
        table = pyogrio.read_dataframe(path, layer=layer, where="GC_CNT_GAD_2025='India'")
        table = table.sort_values('ID_UC_G0').reset_index(drop=True)
        assert table.ID_UC_G0.tolist() == frame.ID_UC_G0.tolist(), 'Unmatched thematic rows'
        assert shapely.equals_exact(table.geometry.array, original.geometry.array, 1e-8, normalize=True).all(), 'Theme boundaries differ'
        # Preserve each source theme's values, including rounded common fields,
        # missing values and original sentinel codes. Do not merge conflicting columns.
        tables[theme] = pd.DataFrame(table.drop(columns='geometry'))
        themes.append({'table': theme, 'source_layer': layer, 'rows': len(table), 'columns': len(table.columns)-1})
    report = {'input_features': len(all_centres), 'other_countries_excluded': len(all_centres)-len(frame),
              'published_features': len(frame), 'published_invalid_geometries': int((~frame.is_valid).sum()),
              'published_duplicate_ids': int(frame.ID_UC_G0.duplicated().sum()),
              'published_duplicate_geometries': int(frame.geometry.normalize().duplicated().sum()),
              'geometry_repairs': repairs, 'themes': themes,
              'reference_epoch': 2025, 'source_grid_resolution_m': 1000,
              'selection': "GC_CNT_GAD_2025 = 'India'; verified GC_CNT_UNN_2025 also equals India"}
    return frame, tables, report, extras


def flat(frame):
    data = pd.DataFrame(frame.drop(columns='geometry'))
    data['geometry_wkt'] = shapely.to_wkt(frame.geometry.array, rounding_precision=-1)
    return data


def content_digest(frame, tables):
    digest = hashlib.sha256(flat(frame).to_csv(index=False, lineterminator='\n').encode())
    for name, table in sorted(tables.items()):
        digest.update(name.encode())
        digest.update(table.to_csv(index=False, lineterminator='\n').encode())
    return digest.hexdigest()


def assert_attributes(expected, actual):
    expected, actual = expected.copy(), actual.copy()
    actual = actual[expected.columns]
    for col in expected.columns:
        if col.endswith('_json'):
            def canonical(value):
                return json.dumps(json.loads(value) if isinstance(value, str) else value, sort_keys=True, ensure_ascii=False)
            expected[col] = expected[col].map(canonical)
            actual[col] = actual[col].map(canonical)
            continue
        if col.endswith('_utc'):
            expected[col] = pd.to_datetime(expected[col], utc=True)
            actual[col] = pd.to_datetime(actual[col], utc=True)
            continue
        if pd.api.types.is_string_dtype(expected[col]) or expected[col].dtype == object:
            expected[col] = expected[col].fillna('').astype(str)
            actual[col] = actual[col].fillna('').astype(str)
    pd.testing.assert_frame_equal(expected.reset_index(drop=True), actual.reset_index(drop=True),
                                  check_dtype=False, check_exact=False, rtol=1e-12, atol=1e-10)


def zipped(path, files, extras):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for source, name in files:
            archive.write(source, name)
        for name, value in extras.items():
            archive.writestr(name, value)


def package(frame, tables, kind, version, date, source, report, excluded, extras, output, base, country_info=None, edition_revision=1):
    spec = dict(SPECS[kind])
    with_minor = kind == 'power' and 'minor_line' in report.get('extraction', {}).get('selected_power_tags', [])
    if kind == 'power' and not with_minor:
        spec['note'] = 'Mapped lines, cables and substations within India; community coverage is incomplete.'
    stem = spec['prefix'] + '-' + (version.replace(' ', '-').replace('.', '_') + '-' if kind == 'urban' else '') + date
    if edition_revision > 1:
        stem += '-v'+str(edition_revision)
    display_version = version + (' · ' + date if kind == 'urban' else '')
    if kind == 'power' and edition_revision > 1:
        display_version += f' · v{edition_revision}' + (' (minor lines included)' if with_minor else '')
    work = output / stem
    work.mkdir(parents=True, exist_ok=True)
    key = 'feature_id' if kind == 'power' else 'ID_UC_G0'
    evidence = {'source': source, 'citation': spec['citation'], 'credit': spec['credit'],
                'license': spec['license'], 'license_url': spec['license_url'], 'version': version,
                'snapshot_date': date, 'validation': report, 'excluded_records': excluded,
                'country_outline': country_info,
                'geometry_processing': ('Source OSM geometry assembled, invalid shapes withheld, clipped to repository India outline.' if kind == 'power' else
                    'India-labelled source centres retained whole. Native Mollweide topology repaired only within 0.01 m and 0.01 square metres, then reprojected to EPSG:4326. Statistics and source field names preserved.')}
    if edition_revision > 1:
        evidence['edition_revision'] = edition_revision
    readme = f"# {spec['title']}\n\n{spec['note']}\n\nVersion: {display_version}. Source snapshot: {date}. CRS: EPSG:4326.\n\n{spec['citation']}\n\nCredit: {spec['credit']}.\nReuse: {spec['license']} ({spec['license_url']}).\n\n"
    if kind == 'power':
        readme += (('OSM power=line, power=cable and power=minor_line ways and power=substation nodes/areas are included. '
                    'Minor lines are community-tagged distribution lines, usually overhead on poles; no voltage threshold is inferred. '
                    'Minor-line candidates sharing a segment with existing linework or another minor line are withheld pending review; crossings and shared endpoints are retained. '
                    'Towers, generators and power plants are outside this extract. ' if with_minor else
                    'OSM power=line and power=cable ways and power=substation nodes/areas are included. '
                    'Minor distribution lines, towers, generators and power plants are outside this extract. ')+
                   'Voltage is retained as tagged, including multiple values; missing voltage is blank. '
                   'Tags do not establish an authoritative transmission/distribution classification or operating status. '
                   'Non-area relations are not converted into invented substation polygons. '
                   'Distinct OSM line IDs at coincident geometries are retained, since circuits may differ. '
                   'Reviewed duplicate substation footprints are represented once; source_aliases_json retains the other original IDs and tags. '
                   'source_date is the Geofabrik edition date; osm_updated_utc is an edit timestamp, not an observation date. '
                   'The boundary mask is a selection convention, not a statement on disputed borders.\n\n'
                   'Join formats using feature_id. The CSV has WKT geometry; the GeoPackage separates power_lines, substation_points and substation_polygons. '
                   + ('Minor distribution lines use the minor_distribution_lines layer in GeoPackage and the layer/power fields in CSV and GeoJSON. '
                      'Earlier editions remain available and do not contain minor distribution lines. ' if with_minor else '')+
                   'Keep OpenStreetMap attribution and the ODbL licence with redistributed or derived databases.\n')
    else:
        readme += ('These are model-derived 2025 urban-centre extents, not municipal or legal boundaries. '
                   'The 1 km grid definition uses population-density and settlement-size thresholds; smaller settlements are not included. '
                   'Different attributes refer to different years, with modelled/interpolated estimates and projections where documented. '
                   'The 2026 publication date is not an observation year. '
                   'Join every thematic table to urban_centres using ID_UC_G0. Geometry appears once, with general characteristics. '
                   'All 14 additional thematic tables retain their original source values and missing/sentinel codes; common fields can have source rounding differences. '
                   'The CSV and GeoJSON ZIPs include the thematic CSVs; the GeoPackage contains equivalent non-spatial tables. '
                   'Original source manuals and readme are included unchanged for field definitions and source-specific qualifications. '
                   'The regional source archive includes global centroids; those unrelated points are not republished.\n')
    extras = {**extras, 'README.md': readme, 'provenance.json': json.dumps(evidence, ensure_ascii=False, indent=2)+'\n'}
    csv_files = []
    primary_csv = work / ('power_grid.csv' if kind == 'power' else 'urban_centres.csv')
    data = flat(frame)
    data.to_csv(primary_csv, index=False, lineterminator='\n')
    string_columns = {c:str for c in data.columns if pd.api.types.is_string_dtype(data[c]) or data[c].dtype == object}
    numeric_nulls = {c:[''] for c in data.columns if c not in string_columns}
    back = pd.read_csv(primary_csv, keep_default_na=False, na_values=numeric_nulls,
                       float_precision='round_trip', dtype=string_columns)
    assert back[key].tolist() == frame[key].tolist()
    assert shapely.equals_exact(shapely.from_wkt(back.geometry_wkt), frame.geometry.array, 1e-10, normalize=True).all()
    assert_attributes(data, back)
    csv_files.append((primary_csv, primary_csv.name))
    for name, table in sorted(tables.items()):
        csv = work / (name + '.csv')
        table.to_csv(csv, index=False, lineterminator='\n')
        back = pd.read_csv(csv, float_precision='round_trip')
        assert_attributes(table, back)
        csv_files.append((csv, 'statistics/' + csv.name))
    csv_zip = output / (stem + '.csv.zip')
    zipped(csv_zip, csv_files, extras)
    gpkg = work / (stem + '.gpkg')
    if gpkg.exists():
        gpkg.unlink()
    groups = [(name, frame.loc[frame.layer.eq(name)].copy()) for name in sorted(frame.layer.unique())] if kind == 'power' else [('urban_centres', frame)]
    for name, group in groups:
        group.to_file(gpkg, layer=name, driver='GPKG', index=False)
        back = gpd.read_file(gpkg, layer=name)
        assert back.crs.to_epsg() == 4326 and back[key].tolist() == group[key].tolist() and back.is_valid.all()
        assert shapely.equals_exact(back.geometry.array, group.geometry.array, 1e-8, normalize=True).all()
        assert_attributes(group.drop(columns='geometry'), back.drop(columns='geometry'))
    for name, table in sorted(tables.items()):
        pyogrio.write_dataframe(table, gpkg, layer=name, driver='GPKG')
        assert_attributes(table, pyogrio.read_dataframe(gpkg, layer=name))
    gpkg_zip = output / (stem + '.gpkg.zip')
    zipped(gpkg_zip, [(gpkg, gpkg.name)], extras)
    geojson = work / (stem + '.geojson')
    frame.to_file(geojson, driver='GeoJSON', index=False)
    back = gpd.read_file(geojson)
    assert back.crs.to_epsg() == 4326 and back[key].tolist() == frame[key].tolist() and back.is_valid.all()
    assert shapely.equals_exact(back.geometry.array, frame.geometry.array, 1e-8, normalize=True).all()
    assert_attributes(frame.drop(columns='geometry'), back.drop(columns='geometry'))
    geojson_zip = output / (stem + '.geojson.zip')
    zipped(geojson_zip, [(geojson, geojson.name)] + csv_files[1:], extras)
    write_json(output / (stem + '-provenance.json'), evidence)
    return {'id': stem, 'collection': spec['collection'], 'title': spec['title'],
            'version': display_version, 'snapshot_date': date, 'coverage_note': spec['note'],
            **({'edition_revision': edition_revision} if edition_revision > 1 else {}),
            'source_url': spec['source_url'], 'credit': spec['credit'], 'license': spec['license'], 'license_url': spec['license_url'],
            'feature_count': len(frame), 'content_sha256': content_digest(frame, tables), 'validation': report,
            'downloads': [{'format': fmt, 'filename': path.name, 'url': base+'/'+path.name, 'bytes': path.stat().st_size, 'sha256': sha(path)}
                          for fmt, path in [('CSV (WKT) · ZIP', csv_zip), ('GeoPackage · ZIP', gpkg_zip), ('GeoJSON · ZIP', geojson_zip)]]}


def retain_editions(old, additions):
    result = list(old)
    for entry in additions:
        prior = next((e for e in result if e['id'] == entry['id']), None)
        if prior:
            assert prior == entry, 'A published dated edition is immutable'
        elif not any(e['collection'] == entry['collection'] and e['content_sha256'] == entry['content_sha256'] for e in result):
            result.append(entry)
    return result


def register(index, output, origin):
    for path in ['docs/grid-urban/editions.json', 'docs/_data/grid_urban_editions.json']:
        write_json(ROOT/path, index)
    for spec in SPECS.values():
        entries = sorted([e for e in index['editions'] if e['collection'] == spec['collection']], key=lambda e: (e['snapshot_date'], e.get('edition_revision',1)), reverse=True)
        latest = entries[0]
        folder = ROOT / 'data' / spec['category'] / spec['folder']
        files = [{'filename': f['filename'], 'format': f['format'], 'size_bytes': f['bytes'],
                  'size': f"{f['bytes']/1048576:.1f} MB", 'sha256': f['sha256'], 'edition': e['version'],
                  'storage': 'release', 'release_tag': f['url'].split('/releases/download/')[1].rsplit('/',1)[0],
                  'row_count': e['feature_count'], 'coordinate_system': 'EPSG:4326', 'derived': True}
                 for e in entries for f in e['downloads']]
        metadata = {'name': spec['collection'], 'title': spec['title'], 'description': spec['description'],
                    'category': spec['category'], 'level': spec['folder'], 'dataset_kind': 'versioned-geodata',
                    'guide_url': '/grid-urban/#'+spec['collection'], 'guide_label': 'Choose version & download',
                    'coverage': {'spatial': spec['note'], 'temporal': 'See version and attribute dates', 'admin_level': None},
                    'sources': [{'name':spec['credit'], 'url':spec['source_url'], 'authority':spec['credit']}],
                    'license': {'id':spec['license'], 'name':spec['license'], 'url':spec['license_url']},
                    'citation':spec['citation'], 'formats':[f['format'] for f in latest['downloads']],
                    'coordinate_system':'EPSG:4326', 'storage':{'repo_files':False,'release_tag':files[0]['release_tag']},
                    'last_updated':latest['snapshot_date'], 'checked_on':index['checked_on'], 'files':files,
                    'attributes': ({'feature_id':'OSM type/id, the unique CSV/GIS join key', 'power':'Original line, cable, minor_line or substation tag; minor_line appears in v2 onward',
                                    'voltage':'Original OSM voltage tag; blank if unknown', 'tags_json':'All original source tags',
                                    'source_aliases_json':'Original IDs and tags for verified duplicate substation footprints represented by this polygon',
                                    'clipped_to_india':'Whether geometry was clipped to the repository country outline', 'geometry_wkt':'EPSG:4326 geometry in CSV'}
                                   if spec['category']=='energy' else {'ID_UC_G0':'Unique urban-centre ID and key for all thematic tables',
                                    'GC_UCN_MAI_2025':'Source main name', 'GC_UCA_KM2_2025':'Source urban-centre area in square kilometres',
                                    'GC_POP_TOT_2025':'Source population estimate for 2025', 'geometry_repaired':'True for a verified negligible native-coordinate topology repair',
                                    'geometry_wkt':'EPSG:4326 polygon in CSV; other fields documented in the bundled original source manual'})}
        towns = next((e for e in entries if e.get('layer') == 'town-clusters'), None)
        if towns:
            metadata['description'] = ('GHSL urban-centre polygons with linked statistics and a separate smaller-town layer. '
                                       '2025 modelled extents at 1 km resolution, with dated CSV and GIS downloads.')
            metadata['coverage']['spatial'] = 'India: urban centres and dense/semi-dense town clusters. 1 km modelled extents; choose a layer.'
            metadata['guide_label'] = 'Choose layer, version & download'
            metadata['sources'].append({'name': 'GHSL GHS-SMOD R2023A V2.0', 'url': towns['source_url'],
                                        'authority': 'European Commission, Joint Research Centre'})
            metadata['sources'].append({'name': 'DataMeet India selection outline',
                                        'url': origin+'/tree/main/data/administrative/country', 'authority': 'DataMeet Community'})
            metadata['citation'] += ' Smaller-town layer: '+towns['citation']
            metadata['attributes'].update({'feature_id': 'Derived smaller-town patch ID; distinct from UCDB centre IDs',
                                          'class_code': 'Town layer: 22 semi-dense urban cluster, 23 dense urban cluster',
                                          'area_km2': 'Town layer: exported footprint area in World Mollweide',
                                          'source_cells': 'Town layer: cells in the original patch before country clipping',
                                          'clipped_to_india': 'Town layer: original class patch clipped to India',
                                          'urban_overlap_trimmed_m2': 'Town layer: reprojection overlap removed against existing urban centres'})
        write_json(folder/'metadata.json', metadata)
        provenance = output/(latest['id']+'-provenance.json')
        if provenance.exists() and latest.get('layer') != 'town-clusters':
            write_json(folder/'provenance.json', read_json(provenance))
            with zipfile.ZipFile(output/(latest['id']+'.csv.zip')) as z:
                readme = z.read('README.md').decode()
            owner, repository = origin.removeprefix('https://github.com/').split('/')
            (folder/'README.md').write_text(readme+f'\nDownloads: https://{owner}.github.io/{repository}/grid-urban/#{spec["collection"]}\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, required=True)
    parser.add_argument('--extracted', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--snapshot-date', required=True)
    parser.add_argument('--release-tag', required=True)
    parser.add_argument('--register', action='store_true')
    parser.add_argument('--include-minor-lines', action='store_true', help='Publish power edition v2 with minor distribution lines')
    parser.add_argument('--power-date', help='Build only this dated power extract from the source manifest')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = read_json(args.sources/'sources.json')
    origin = subprocess.check_output(['git','remote','get-url','origin'], cwd=ROOT, text=True).strip().removesuffix('.git')
    assert origin.startswith('https://github.com/')
    revision = subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip()
    country_path = 'data/administrative/country/india-composite.geojson'
    country_bytes = subprocess.check_output(['git','show',revision+':'+country_path], cwd=ROOT)
    country = gpd.GeoDataFrame.from_features(json.loads(country_bytes)['features'], crs=4326).geometry.union_all()
    assert country.is_valid
    country_info = {'path':country_path,'revision':revision,'sha256':hashlib.sha256(country_bytes).hexdigest(),
                    'source_url':origin+'/blob/'+revision+'/data/administrative/country/README.md','license':'CC-BY-4.0'}
    index_path = ROOT/'docs/grid-urban/editions.json'
    old = read_json(index_path)['editions'] if index_path.exists() else []
    additions = []
    selected_sources = [s for s in manifest['sources'] if s['kind']=='power' and s['version']==args.power_date] if args.power_date else manifest['sources']
    assert selected_sources, 'No source manifest entry matches the requested date'
    for source in selected_sources:
        path = args.sources/source['file']
        assert sha(path) == source['sha256'] and path.stat().st_size == source['bytes']
        kind, version = source['kind'], source['version']
        if kind == 'power':
            date = version
            extraction = read_json(args.extracted/('power-'+date+'-extraction.json'))
            assert extraction['source_sha256'] == source['sha256']
            assert ('minor_line' in extraction.get('selected_power_tags', [])) == args.include_minor_lines, 'Extraction scope does not match requested edition'
            frame, report, excluded = clean_power(gpd.read_parquet(args.extracted/('power-'+date+'.parquet')),country)
            report['extraction'] = {k:v for k,v in extraction.items() if k!='excluded_records'}
            excluded += extraction['excluded_records']
            tables, extras = {}, {}
        else:
            date = args.snapshot_date
            frame, tables, report, extras = select_urban(path, args.output)
            excluded = []
        digest = content_digest(frame,tables)
        revision_number = 2 if kind == 'power' and args.include_minor_lines else 1
        prior = next((e for e in old if e['collection']==SPECS[kind]['collection'] and e['snapshot_date']==date and e.get('edition_revision',1)==revision_number and not e.get('layer')), None)
        if prior:
            assert prior['content_sha256']==digest and prior['validation']==report, 'Existing dated data changed'
            for f in prior['downloads']:
                if (args.output/f['filename']).exists():
                    assert sha(args.output/f['filename'])==f['sha256']
            additions.append(prior)
        else:
            additions.append(package(frame,tables,kind,version,date,source,report,excluded,extras,args.output,
                                     origin+'/releases/download/'+args.release_tag,country_info if kind=='power' else None, revision_number))
        print(kind,version,len(frame),'validated',flush=True)
    index = {'checked_on': args.snapshot_date, 'editions':retain_editions(old,additions)}
    write_json(args.output/'editions.json',index)
    if args.register:
        register(index,args.output,origin)


if __name__ == '__main__':
    main()
