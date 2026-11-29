"""Build non-overlapping India town clusters from the pinned GHSL settlement grid."""
import argparse
import hashlib
import importlib.util
import json
import subprocess
import urllib.request
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import shapely
from rasterio.features import rasterize, shapes
from rasterio.windows import Window, from_bounds

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('grid_builder', ROOT/'scripts/build-grid-urban.py')
grid = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grid)
SOURCE_URL = ('https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_SMOD_GLOBE_R2023A/'
              'GHS_SMOD_E2025_GLOBE_R2023A_54009_1000/V2-0/'
              'GHS_SMOD_E2025_GLOBE_R2023A_54009_1000_V2_0.zip')
SOURCE_SHA = '095879a689b3055461c1cca8d7aae18b95dc497d122754abd1e09e28c4ba49d6'
LICENSE_URL = 'https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_SMOD_GLOBE_R2023A/copyright.txt'
LICENSE_SHA = 'f20723519a580fb35b3499870f0b1baea54f483195105416e547f0014f1610d2'
LANDING = 'https://human-settlement.emergency.copernicus.eu/ghs_smod2023.php'
CITATION = ('Schiavina, M., Melchiorri, M. and Pesaresi, M. GHS-SMOD R2023A, '
            'European Commission, Joint Research Centre. https://doi.org/10.2905/A0DF7A6F-49DE-46EA-9BDE-563437A6E2BA. '
            '2025 epoch, V2.0; India classes 22 and 23 polygonised, clipped and reprojected. '
            'Methodology: Pesaresi et al. (2024), Advances on the Global Human Settlement Layer by joint assessment '
            'of Earth Observation and population survey data. https://doi.org/10.1080/17538947.2024.2390454.')
NOTE = '2025 dense and semi-dense town clusters; 1 km modelled extents. Excludes existing urban centres.'
CLASSES = {22: 'Semi-dense urban cluster', 23: 'Dense urban cluster'}


def fetch(url, path, expected):
    if not path.exists():
        with urllib.request.urlopen(url, timeout=60) as response:
            path.write_bytes(response.read())
    assert grid.sha(path) == expected, 'Source changed: review before accepting a new hash'
    return {'url': url, 'file': path.name, 'sha256': expected, 'bytes': path.stat().st_size}


def patches(array, transform, country):
    """Both classes use four-neighbour connectivity in the R2023A manual, p. 51."""
    shapely.prepare(country)
    rows = []
    for geom, value in shapes(array, mask=np.isin(array, list(CLASSES)), transform=transform, connectivity=4):
        geometry = shapely.geometry.shape(geom)
        assert geometry.is_valid
        if not country.intersects(geometry):
            continue
        code = int(value)
        digest = hashlib.sha256(shapely.to_wkb(shapely.normalize(geometry))).hexdigest()[:20]
        rows.append({'feature_id': f'ghs-smod-2025-{code}-{digest}', 'class_code': code,
                     'settlement_type': CLASSES[code], 'reference_year': 2025,
                     'source_cells': round(geometry.area / 1_000_000),
                     'clipped_to_india': not country.covers(geometry),
                     'geometry': geometry})
    return gpd.GeoDataFrame(rows, crs='ESRI:54009').sort_values('feature_id').reset_index(drop=True)


def polygon_parts(geometry):
    if geometry.geom_type == 'Polygon':
        return [geometry]
    if geometry.geom_type in ('MultiPolygon', 'GeometryCollection'):
        return [part for child in geometry.geoms for part in polygon_parts(child)]
    return []


def overlap_area(left, right):
    pairs = right.sindex.query(left.geometry, predicate='intersects')
    if not pairs.size:
        return 0.0
    return float(shapely.area(shapely.intersection(left.geometry.array[pairs[0]], right.geometry.array[pairs[1]])).sum())


def build(source, country, centres, published_centres):
    with zipfile.ZipFile(source) as archive:
        tif = next(n for n in archive.namelist() if n.endswith('.tif'))
        # Read the source grid without resampling. Padding prevents cutting a
        # component at the raster window while retaining every cell touching India.
        with rasterio.open(f'/vsizip/{source.resolve().as_posix()}/{tif}') as dataset:
            assert dataset.crs.to_string() == 'ESRI:54009'
            assert dataset.res == (1000.0, 1000.0)
            window = from_bounds(*country.bounds, transform=dataset.transform).round_offsets().round_lengths()
            window = Window(window.col_off-10, window.row_off-10, window.width+20, window.height+20)
            array = dataset.read(1, window=window)
            transform = dataset.window_transform(window)
            frame = patches(array, transform, country)
            left, top = transform * (0, 0)
            right, bottom = transform * (array.shape[1], array.shape[0])
            assert not frame.intersects(shapely.box(left, bottom, right, top).boundary).any(), 'Expand the source window to retain whole patches'
            # Independent grid check: polygonisation must reproduce selected cells
            # for every pixel touching the country, including border pixels.
            mask = rasterize([(country, 1)], out_shape=array.shape, transform=transform, all_touched=True).astype(bool)
            back = rasterize(zip(frame.geometry, frame.class_code), out_shape=array.shape, transform=transform)
            selected = mask & np.isin(array, list(CLASSES))
            boundary_raster_false_positives = []
            for row, col in np.argwhere(selected & (back != array)):
                x, y = transform * (int(col), int(row))
                cell = shapely.box(x, y-1000, x+1000, y)
                # GDAL all_touched can burn a pixel just outside a diagonal
                # boundary. Accept exclusion only after exact vector verification.
                assert cell.intersection(country).area == 0, 'A source cell inside India is missing'
                boundary_raster_false_positives.append({'x': x, 'y': y, 'class_code': int(array[row, col])})
                selected[row, col] = False
            assert np.array_equal(back[selected], array[selected])
            assert not np.any(np.isin(back[mask], list(CLASSES)) & ~np.isin(array[mask], list(CLASSES)))
    report = {'input_features': len(frame), 'reference_epoch': 2025, 'grid_resolution_m': 1000,
              'source_class_codes': sorted(CLASSES), 'raster_roundtrip_mismatched_cells': 0,
              'source_cells_touching_india': {str(k): int(((array == k) & selected).sum()) for k in CLASSES},
              'boundary_raster_false_positives': boundary_raster_false_positives}
    report['native_overlap_with_existing_centres_m2'] = overlap_area(frame, centres)
    assert report['native_overlap_with_existing_centres_m2'] < 0.01
    excluded = []
    for i, row in frame.iterrows():
        geometry = row.geometry.intersection(country) if row.clipped_to_india else row.geometry
        parts = polygon_parts(geometry)
        if not parts or sum(p.area for p in parts) <= 0:
            excluded.append({'feature_id': row.feature_id, 'reason': 'boundary_touch_without_area'})
            continue
        frame.at[i, 'geometry'] = shapely.MultiPolygon(parts)
    frame = frame.loc[~frame.feature_id.isin([r['feature_id'] for r in excluded])].copy()
    frame['area_km2'] = frame.area / 1_000_000
    frame = frame.to_crs(4326)
    # Independently projected long grid edges can create tiny wedges. Remove
    # overlap against the exact already-published geometry, and report its area.
    frame['urban_overlap_trimmed_m2'] = 0.0
    pairs = published_centres.sindex.query(frame.geometry, predicate='intersects')
    for index in np.unique(pairs[0]):
        positions = pairs[1][pairs[0] == index]
        existing = shapely.union_all(published_centres.geometry.array[positions])
        geometry = frame.geometry.iloc[index]
        intersection = geometry.intersection(existing)
        if intersection.area <= 0:
            continue
        area = gpd.GeoSeries([intersection], crs=4326).to_crs('ESRI:54009').area.iloc[0]
        # This correction is only for reprojection wedges, not substantive overlap.
        assert area < frame.area_km2.iloc[index] * 1_000_000 * 0.001, 'Unexpected overlap with an existing centre'
        frame.iloc[index, frame.columns.get_loc('urban_overlap_trimmed_m2')] = area
        frame.iloc[index, frame.columns.get_loc('geometry')] = shapely.MultiPolygon(polygon_parts(geometry.difference(existing)))
    frame['area_km2'] = frame.to_crs('ESRI:54009').area / 1_000_000
    assert frame.is_valid.all() and (~frame.is_empty).all() and frame.feature_id.is_unique
    assert not frame.geometry.normalize().duplicated().any()
    published_overlap = overlap_area(frame, published_centres)
    assert published_overlap < 1e-15
    own_pairs = frame.sindex.query(frame.geometry, predicate='intersects')
    own_pairs = own_pairs[:, own_pairs[0] < own_pairs[1]]
    own_overlap = shapely.area(shapely.intersection(frame.geometry.array[own_pairs[0]], frame.geometry.array[own_pairs[1]])).sum()
    assert own_overlap < 1e-15
    report.update(published_features=len(frame), excluded_count=len(excluded), published_invalid_geometries=0,
                  published_duplicate_ids=0, published_duplicate_geometries=0, published_overlap_with_existing_centres_degrees2=published_overlap,
                  published_internal_overlap_degrees2=float(own_overlap), urban_overlap_trimmed_m2=float(frame.urban_overlap_trimmed_m2.sum()),
                  class_counts={str(k): int(v) for k,v in frame.class_code.value_counts().sort_index().items()},
                  clipped_features=int(frame.clipped_to_india.sum()))
    return frame.reset_index(drop=True), report, excluded


def package(frame, evidence, source, license_path, output, date, base):
    stem = f'ghsl-india-town-clusters-R2023A-v2_0-{date}'
    work = output/stem
    work.mkdir(parents=True, exist_ok=True)
    readme = (f'# Smaller town clusters\n\n{NOTE}\n\nGHS-SMOD R2023A V2.0, reference epoch 2025. '
              f'Download snapshot: {date}. CRS: EPSG:4326.\n\n{CITATION}\n\n'
              'Credit: European Commission, Joint Research Centre / GHSL; DataMeet for the India selection outline. '
              f'CC BY 4.0: {LICENSE_URL}\n\n'
              'Class 23 is dense urban clusters (5,000 to below 50,000 people); class 22 is semi-dense urban clusters '
              '(at least 2,500 people, within an urban cluster and away from centres/dense clusters). Both use '
              'four-neighbour cell connectivity, as described in the bundled source manual, printed page 51. '
              'These thresholds define the source clusters, not a newly measured population of each clipped polygon. '
              'The 2025 epoch is modelled/projected from the R2023A inputs, not a 2025 field survey.\n\n'
              'We polygonise only classes 22 and 23 without resampling, clip to the pinned repository India outline, '
              'and exclude the existing urban-centre layer. These are connected grid patches, not named or legal towns. '
              'No population totals or names are inferred. Rural clusters, dispersed villages and peri-urban cells are outside this layer. '
              'Municipal boundaries and building footprints remain separate products. '
              'The country outline is a selection convention, not a statement on disputed borders.\n\n'
              'feature_id is a derived stable hash of the original class patch geometry and the CSV/GIS join key. '
              'source_cells counts cells in that patch before country clipping, not people. '
              'area_km2 is the exported footprint area in World Mollweide. '
              'clipped_to_india flags country clipping; urban_overlap_trimmed_m2 records tiny reprojection wedges '
              'removed to avoid overlap with the exact published urban centres.\n')
    with zipfile.ZipFile(source) as z:
        extras = {'GHSL_Data_Package_2023.pdf': z.read('GHSL_Data_Package_2023.pdf')}
    extras.update({'SOURCE_COPYRIGHT.txt': license_path.read_bytes(), 'README.md': readme,
                   'provenance.json': json.dumps(evidence, ensure_ascii=False, indent=2)+'\n'})
    table = grid.flat(frame)
    csv = work/'town_clusters.csv'
    table.to_csv(csv, index=False, lineterminator='\n')
    back = pd.read_csv(csv, float_precision='round_trip')
    grid.assert_attributes(table.drop(columns='geometry_wkt'), back.drop(columns='geometry_wkt'))
    assert shapely.equals_exact(shapely.from_wkt(back.geometry_wkt), frame.geometry.array, 1e-10, normalize=True).all()
    files = [('CSV (WKT) · ZIP', csv)]
    for extension, driver, label in [('gpkg', 'GPKG', 'GeoPackage'), ('geojson', 'GeoJSON', 'GeoJSON')]:
        path = work/f'town_clusters.{extension}'
        if path.exists():
            path.unlink()
        frame.to_file(path, driver=driver, index=False, **({'layer': 'town_clusters'} if extension == 'gpkg' else {}))
        restored = gpd.read_file(path)
        assert restored.crs.to_epsg() == 4326 and restored.is_valid.all()
        grid.assert_attributes(frame.drop(columns='geometry'), restored.drop(columns='geometry'))
        assert shapely.equals_exact(frame.geometry.array, restored.geometry.array, 1e-8, normalize=True).all()
        files.append((label+' · ZIP', path))
    downloads = []
    for label, path in files:
        zipped = output/f'{stem}.{path.suffix[1:]}.zip'
        grid.zipped(zipped, [(path, path.name)], extras)
        downloads.append({'format': label, 'filename': zipped.name, 'url': base+'/'+zipped.name,
                          'bytes': zipped.stat().st_size, 'sha256': grid.sha(zipped)})
    grid.write_json(output/(stem+'-provenance.json'), evidence)
    return {'id': stem, 'collection': 'urban-settlement-extents', 'layer': 'town-clusters',
            'layer_label': 'Smaller town clusters', 'title': 'Smaller Town Clusters',
            'version': 'R2023A v2.0 · '+date, 'snapshot_date': date, 'coverage_note': NOTE,
            'source_url': LANDING, 'credit': 'European Commission, Joint Research Centre / GHSL; DataMeet outline',
            'license': 'CC-BY-4.0', 'license_url': LICENSE_URL, 'citation': CITATION,
            'feature_count': len(frame), 'content_sha256': grid.content_digest(frame, {}),
            'validation': evidence['validation'], 'downloads': downloads}, readme


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--snapshot-date', required=True)
    parser.add_argument('--release-tag', required=True)
    parser.add_argument('--country-revision', help='Pin the country mask revision when rebuilding a published edition')
    parser.add_argument('--register', action='store_true')
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    source, copyright_path = args.cache/'smod-v2.zip', args.cache/'smod-copyright.txt'
    receipt = fetch(SOURCE_URL, source, SOURCE_SHA)
    license_receipt = fetch(LICENSE_URL, copyright_path, LICENSE_SHA)
    index = grid.read_json(ROOT/'docs/_data/grid_urban_editions.json')
    stem = f'ghsl-india-town-clusters-R2023A-v2_0-{args.snapshot_date}'
    prior = next((e for e in index['editions'] if e['id'] == stem), None)
    if prior:
        # A rerun can restore exact published assets, but cannot overwrite a dated
        # edition with different ZIP timestamps or regenerated GeoPackage bytes.
        for download in prior['downloads']:
            fetch(download['url'], args.output/download['filename'], download['sha256'])
        grid.write_json(args.output/'editions.json', index)
        print('Existing immutable edition verified; no catalog changes.')
        return
    existing = next(e for e in index['editions'] if e['id'] == 'ghsl-india-urban-centres-R2024A-v1_2-2026-11-29')
    centre_download = next(f for f in existing['downloads'] if '.gpkg.' in f['filename'])
    centre_zip = args.cache/centre_download['filename']
    centre_receipt = fetch(centre_download['url'], centre_zip, centre_download['sha256'])
    with zipfile.ZipFile(centre_zip) as z:
        name = next(n for n in z.namelist() if n.endswith('.gpkg'))
        target = args.cache/'published-centres.gpkg'
        target.write_bytes(z.read(name))
    published_centres = gpd.read_file(target, layer='urban_centres')
    # Published coordinates reproduce integer grid vertices within roundoff.
    centres = published_centres.to_crs('ESRI:54009')
    centres.geometry = shapely.set_precision(centres.geometry.array, 0.001)
    revision = subprocess.check_output(['git', 'rev-parse', args.country_revision or 'HEAD'], cwd=ROOT, text=True).strip()
    country_path = 'data/administrative/country/india-composite.geojson'
    country_bytes = subprocess.check_output(['git', 'show', revision+':'+country_path], cwd=ROOT)
    country = gpd.GeoDataFrame.from_features(json.loads(country_bytes)['features'], crs=4326).to_crs('ESRI:54009').geometry.union_all()
    frame, report, excluded = build(source, country, centres, published_centres)
    origin = subprocess.check_output(['git', 'remote', 'get-url', 'origin'], cwd=ROOT, text=True).strip().removesuffix('.git')
    evidence = {'source': receipt, 'source_license': license_receipt, 'citation': CITATION,
                'snapshot_date': args.snapshot_date, 'validation': report, 'excluded_records': excluded,
                'existing_centres': centre_receipt,
                'country_outline': {'path': country_path, 'revision': revision, 'sha256': hashlib.sha256(country_bytes).hexdigest(),
                                    'source_url': origin+'/blob/'+revision+'/'+country_path, 'license': 'CC-BY-4.0'},
                'method': 'Four-connected class 22/23 patches, no grid resampling; India clipping; exact published urban-centre overlap removal.'}
    entry, readme = package(frame, evidence, source, copyright_path, args.output, args.snapshot_date,
                            origin+'/releases/download/'+args.release_tag)
    index['editions'] = grid.retain_editions(index['editions'], [entry])
    index['checked_on'] = args.snapshot_date
    grid.write_json(args.output/'editions.json', index)
    if args.register:
        grid.register(index, args.output, origin)
        folder = ROOT/'data/urban/settlement-extents'
        grid.write_json(folder/'town-clusters-provenance.json', evidence)
        (folder/'README-town-clusters.md').write_text(readme, encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
