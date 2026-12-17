"""Build grouped road downloads and complete Census district Shapefile bundles.

Run after generate-catalog.py. Original source files and download URLs are kept.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

import yaml

ROOT = Path(__file__).resolve().parents[1]


def build():
    catalog = yaml.safe_load((ROOT / 'docs/_data/catalog.yml').read_text(encoding='utf-8'))
    by_id = {item['name']: item for item in catalog}
    collections = []
    labels = {'road-network': 'Existing road network', 'road-proposals': 'Proposed roads',
              'habitations': 'Habitations', 'facilities': 'Facilities', 'block-boundaries': 'Block boundaries'}
    for name in ['admin-districts', 'infra-rural-roads', 'infra-pmgsy-roads']:
        item = by_id[name]
        collection = {key: item[key] for key in ['name', 'title', 'description', 'license_id', 'sources']}
        collection['metadata_url'] = 'https://github.com/yashveeeeeeer/india-geodata/blob/main/' + item['url'] + '/metadata.json'
        collection['files'] = []
        if name == 'admin-districts':
            for year in [2001, 2011]:
                source = ROOT / item['url'] / f'census-{year}'
                files = sorted(source.glob('*'))
                required = {'.shp', '.shx', '.dbf', '.prj'}
                if not required.issubset({f.suffix.lower() for f in files}):
                    raise ValueError(f'Incomplete Shapefile: {source}')
                target = ROOT / f'docs/downloads/files/districts-census-{year}.zip'
                target.parent.mkdir(parents=True, exist_ok=True)
                # Fixed ZIP metadata keeps unchanged bundles byte-for-byte reproducible.
                with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
                    for f in files:
                        if not f.is_file():
                            continue
                        info = zipfile.ZipInfo(f.name, date_time=(2000, 1, 1, 0, 0, 0))
                        info.create_system = 3  # Match the published Unix header on every platform.
                        info.compress_type = zipfile.ZIP_DEFLATED
                        # Read Git bytes so Windows line-ending conversion cannot alter sources.
                        original = subprocess.check_output(['git', 'show', 'HEAD:' + f.relative_to(ROOT).as_posix()], cwd=ROOT)
                        archive.writestr(info, original)
                collection['files'].append({'id': f'census-{year}', 'layer': 'District boundaries', 'region': 'India',
                    'edition': f'Census {year}', 'format': 'Shapefile ZIP', 'url': f'/downloads/files/{target.name}',
                    'bytes': target.stat().st_size, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
                    'note': 'Complete Shapefile with all original components and source README. Other source editions remain in the original file list.'})
        else:
            for index, file in enumerate(item['files']):
                filename = file['name']
                if name == 'infra-rural-roads':
                    if file['storage'] == 'release':
                        kind, region = 'road-network', filename
                    else:
                        kind, region = filename.split('/', 1)
                    region = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', Path(region).stem).replace('_', ' ')
                    region = {'Tamilnadu': 'Tamil Nadu', 'Jammu And Kashmir': 'Jammu & Kashmir', 'Karnataka-split': 'Karnataka'}.get(region, region)
                    layer = labels[kind]
                    note = 'Source reference date is unverified.'
                else:
                    region = 'India'
                    key = re.sub(r'\.(geojsonl\.7z|parquet|pmtiles)$', '', filename)
                    layer = {'pmgsy_roads': 'Existing road network', 'pmgsy_roads_candidates': 'Candidate roads',
                             'pmgsy_roads_proposals_i': 'Proposed roads -- Phase I', 'pmgsy_roads_proposals_ii': 'Proposed roads -- Phase II',
                             'pmgsy_roads_proposals_iii': 'Proposed roads -- Phase III', 'pmgsy_roads_proposals_rcplwea': 'Proposed roads -- RCPLWEA',
                             'GatiShakti_MORD_Bridges': 'Bridges -- MoRD', 'GatiShakti_PMGSY_Bridges': 'Bridges -- PMGSY'}[key]
                    note = 'Source reference date unverified. Existing roads, candidates, proposals and bridges are separate layers.'
                collection['files'].append({'id': str(index), 'layer': layer, 'region': region,
                    'edition': 'Source date unverified', 'format': file['format'], 'url': file['download_url'], 'size': file['size'], 'note': note})
        if name == 'infra-rural-roads':
            for layer in labels.values():
                rows = [f for f in collection['files'] if f['layer'] == layer]
                if len({f['region'] for f in rows}) != len(rows):
                    raise ValueError(f'Duplicate regional download for {layer}')
                for row in rows:
                    row['note'] = f"This layer covers {len(rows)} states and union territories. " + row['note']
        collections.append(collection)
    output = ROOT / 'docs/_data/grouped_downloads.json'
    output.write_text(json.dumps(collections, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'{len(collections)} collections; {sum(len(c["files"]) for c in collections)} grouped downloads')


if __name__ == '__main__':
    build()
