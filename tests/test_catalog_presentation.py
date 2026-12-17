import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import yaml

ROOT = Path(__file__).resolve().parents[1]


class CatalogueTests(unittest.TestCase):
    def test_format_counts_reference_downloads(self):
        folder = ROOT / 'docs/_data'
        catalog = yaml.safe_load((folder / 'catalog.yml').read_text(encoding='utf-8'))
        by_name = {item['name']: item for item in catalog}
        seen = set()
        with (folder / 'format_counts.csv').open(encoding='utf-8', newline='') as stream:
            for row in csv.DictReader(stream):
                item = by_name[row['dataset']]
                layer = row['layer']
                key = (item['name'], layer)
                self.assertNotIn(key, seen)
                seen.add(key)
                self.assertNotEqual(row['geojsonl'], row['parquet'], key)
                for value in (row['geojsonl'], row['parquet']):
                    self.assertEqual(value, f"{int(value.replace(',', '')):,}", key)
                if item['storage'] == 'external':
                    self.assertTrue({'parquet', 'geojsonl.7z'} <= set(item['formats']), key)
                    continue
                files = {f['name'] for f in item['files']}
                self.assertIn(layer + '.geojsonl.7z', files)
                self.assertTrue({layer + '.parquet', layer + '.parquet.meta.json'} & files, key)
        self.assertTrue(seen)

    def test_explicit_download_sizes(self):
        spec = importlib.util.spec_from_file_location('catalog', ROOT/'scripts/generate-catalog.py')
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        with patch.object(generator, 'fetch_release_assets', side_effect=AssertionError):
            for folder in ('census/historical', 'air-quality'):
                path = ROOT/'data'/folder/'metadata.json'
                item = generator.process_metadata_file(str(path), str(ROOT))
                self.assertTrue(item['files'])
                for file in item['files']:
                    if file['storage'] == 'release':
                        size = file['size_bytes']
                    else:
                        key = (path.parent/file['name']).relative_to(ROOT).as_posix()
                        size = int(subprocess.check_output(['git', 'cat-file', '-s', ':' + key], cwd=ROOT))
                    self.assertEqual(file['size'], generator.human_size(size))

    def test_public_size_uses_git_bytes(self):
        spec = importlib.util.spec_from_file_location("catalog", ROOT / "scripts/generate-catalog.py")
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            folder = repo / "test layer"
            folder.mkdir()
            (repo / ".gitattributes").write_bytes(b"*.csv text eol=crlf\n*.bin -text\n")
            path = folder / "two words.csv"
            path.write_bytes(b"a\r\nb\r\n")
            (folder / "reference.bin").write_bytes(b"a\r\nb\r\n")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)

            def labels():
                files = generator.scan_directory_files(folder, "data/test")
                return {file["name"]: file["size"] for file in files}

            self.assertEqual(labels(), {"two words.csv": "4 B", "reference.bin": "6 B"})
            meta = {"files": [{"filename": path.name, "storage": "repo"}]}
            self.assertEqual(generator.build_file_list(meta, folder, "data/test")[0]["size"], "4 B")
            path.write_bytes(b"new values\n")
            (folder / "new.csv").write_bytes(b"data\n")
            self.assertEqual(labels()["two words.csv"], "11 B")
            self.assertEqual(labels()["new.csv"], "5 B")

    def test_shapefile_components(self):
        spec = importlib.util.spec_from_file_location('catalog', ROOT/'scripts/generate-catalog.py')
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        files = generator.scan_directory_files(ROOT/'data/survey-of-india', 'data/survey-of-india')
        self.assertFalse(any(f['name'].lower().endswith('.sr.lock') for f in files))
        for ext in ['sbn', 'sbx']:
            self.assertEqual(generator.get_format_from_filename('sample.' + ext), 'shapefile')
        self.assertEqual(generator.get_format_from_filename('india_pincodes.shp.z01'), 'zip-part')

    def test_simplified_parliamentary_download(self):
        path = 'data/electoral/parliamentary-constituencies/national/india_pc_2019_simplified.geojson'
        raw = subprocess.check_output(['git', 'show', 'HEAD:' + path], cwd=ROOT)
        for source in ('_data/electoral_editions.json', 'electoral/editions.json',
                       'nightlights/boundary-editions.json'):
            registry = json.loads((ROOT/'docs'/source).read_bytes())
            entry = next(e for e in registry['editions'] if e['id'] == 'datameet-pc-simplified')
            link = next(f for f in entry['downloads'] if f['url'].endswith('/' + path))
            self.assertEqual(link['bytes'], len(raw), source)
            self.assertEqual(link['sha256'], hashlib.sha256(raw).hexdigest(), source)
        nightlights = json.loads((ROOT/'docs/nightlights/boundary-editions.json').read_bytes())
        index = (ROOT/'docs/electoral/editions.json').read_bytes()
        self.assertEqual(nightlights['published_boundary_index_sha256'], hashlib.sha256(index).hexdigest())
        self.assertEqual(index, (ROOT/'docs/_data/electoral_editions.json').read_bytes())

    def test_building_archives(self):
        spec = importlib.util.spec_from_file_location('catalog', ROOT/'scripts/generate-catalog.py')
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        for volume in ('001', '002', '003'):
            name = 'ms_buildings_india.geojsonl.7z.' + volume
            self.assertEqual(generator.get_format_from_filename(name), 'geojsonl.7z')
        meta = ROOT/'data/buildings/urban/metadata.json'
        assets = [dict(name='PB_AMRUT_Buildings.parquet' + suffix, size=1, url='https://example.org/')
                  for suffix in ('', '.damaged')]
        with patch.object(generator, 'fetch_release_assets', return_value=assets):
            urban = generator.process_metadata_file(str(meta), str(ROOT))
        self.assertEqual([f['name'] for f in urban['files']], ['PB_AMRUT_Buildings.parquet'])

    def test_municipal_geojson_copies(self):
        root = ROOT/'data/urban/municipal-boundaries'
        metadata = json.loads((root/'metadata.json').read_bytes())
        catalogue = yaml.safe_load((ROOT/'docs/_data/catalog.yml').read_text(encoding='utf-8'))
        files = {f['name'] for item in catalogue if item['name'] == metadata['name'] for f in item['files']}
        for path in metadata['storage']['archive_only']:
            source = root / path
            derived = source.with_suffix('.checked.geojson')
            self.assertNotIn(path, files)
            self.assertIn(derived.relative_to(root).as_posix(), files)
            raw = source.read_text(encoding='utf-8-sig')
            if path == 'kochi/KCH_wards.geojson':
                features = [json.loads(line) for line in raw.splitlines() if line.strip()]
            else:
                features = json.JSONDecoder().raw_decode(raw)[0]['features']
            output = json.loads(derived.read_bytes())
            self.assertEqual(output['type'], 'FeatureCollection')
            self.assertEqual([f['properties'] for f in features],
                             [f['properties'] for f in output['features']], path)

    def test_release_only_and_mixed_directories(self):
        spec = importlib.util.spec_from_file_location('catalog', ROOT/'scripts/generate-catalog.py')
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        asset = {'name': 'layer.parquet', 'size': 123, 'url': 'https://example.org/layer.parquet'}
        with patch.object(generator, 'fetch_release_assets', return_value=[asset]):
            for path, expected in [('police', {'release'}), ('administrative/states', {'release', 'repo'}),
                                   ('administrative/districts', {'release', 'repo'}), ('postal', {'release', 'repo'})]:
                metadata = ROOT / 'data' / path / 'metadata.json'
                item = generator.process_metadata_file(str(metadata), str(ROOT))
                self.assertEqual({f['storage'] for f in item['files']}, expected, path)

    def test_urban_downloads_partition_the_shared_release(self):
        catalog = yaml.safe_load((ROOT/'docs/_data/catalog.yml').read_text(encoding='utf-8'))
        files = []
        for name in ('wards', 'slums', 'localities'):
            item = next(e for e in catalog if e['name'] == 'urban-' + name)
            metadata = json.loads((ROOT/item['url']/'metadata.json').read_text(encoding='utf-8'))
            expected = {layer + '.' + ext for layer in metadata['storage']['release_layers']
                        for ext in ('parquet', 'pmtiles', 'geojsonl.7z')}
            self.assertEqual({f['name'] for f in item['files']}, expected)
            files.extend(f['download_url'] for f in item['files'])
        self.assertEqual(len(files), len(set(files)))

    def test_rural_road_downloads_are_complete_archives(self):
        groups = json.loads((ROOT/'docs/_data/grouped_downloads.json').read_text(encoding='utf-8'))
        roads = next(e for e in groups if e['name'] == 'infra-rural-roads')
        network = [f for f in roads['files'] if f['layer'] == 'Existing road network']
        self.assertEqual(len(network), 29)
        self.assertEqual(len({f['region'] for f in network}), 29)
        self.assertTrue(all(f['url'].endswith('.zip') and '-split.' not in f['url'] for f in network))
        karnataka = next(f for f in network if f['region'] == 'Karnataka')
        self.assertTrue(karnataka['url'].endswith('/infra/rural-roads-large/Karnataka.zip'))

    def test_pmgsy_downloads_survive_without_release_api_access(self):
        spec = importlib.util.spec_from_file_location('catalog', ROOT/'scripts/generate-catalog.py')
        catalog_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(catalog_module)
        metadata = ROOT/'data/infrastructure/pmgsy-roads/metadata.json'
        with patch.object(catalog_module, 'fetch_release_assets', side_effect=AssertionError('Release API unavailable')):
            generated = catalog_module.process_metadata_file(str(metadata), str(ROOT))
        catalog = yaml.safe_load((ROOT/'docs/_data/catalog.yml').read_text(encoding='utf-8'))
        expected = next(item for item in catalog if item['name'] == 'infra-pmgsy-roads')
        self.assertEqual(len(generated['files']), 24)
        self.assertEqual(generated['files'], expected['files'])

    def test_subjects_and_metadata_stay_consistent(self):
        catalog = yaml.safe_load((ROOT/'docs/_data/catalog.yml').read_text(encoding='utf-8'))
        subjects = json.loads((ROOT/'docs/_data/subjects.json').read_text())
        ids = {s['id'] for s in subjects}
        self.assertEqual(len(catalog),len({e['name'] for e in catalog}))
        for item in catalog:
            self.assertIn(item['category'], ids)
            metadata = ROOT / item['url'] / 'metadata.json'
            if not metadata.exists():
                continue
            m = json.loads(metadata.read_text(encoding='utf-8'))
            if m.get('name') == item['name']:
                self.assertEqual(item['category'],m['category'])
                self.assertEqual(item.get('guide_url'),m.get('guide_url'))
                self.assertEqual(item.get('coverage'),m.get('coverage'))
        by_id = {e['name']: e for e in catalog}
        self.assertEqual(by_id['population-density']['category'],'census')
        self.assertNotEqual(by_id['admin-districts']['coverage']['temporal'],'2024')
        self.assertTrue(by_id['nightlights-dmsp-viirs']['guide_url'].endswith('#earlier-district-harmonized'))

    def test_bundles_preserve_every_original_source_byte(self):
        groups = json.loads((ROOT/'docs/_data/grouped_downloads.json').read_text())
        for entry in groups[0]['files']:
            archive = ROOT / 'docs' / entry['url'].lstrip('/')
            self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),entry['sha256'])
            source = ROOT / 'data/administrative/districts' / entry['id']
            with zipfile.ZipFile(archive) as z:
                self.assertTrue({'.shp','.shx','.dbf','.prj'}.issubset({Path(f).suffix for f in z.namelist()}))
                for file in source.iterdir():
                    original = subprocess.check_output(['git','show','HEAD:'+file.relative_to(ROOT).as_posix()],cwd=ROOT)
                    self.assertEqual(z.read(file.name), original)

    def test_grouping_preserves_all_original_road_downloads(self):
        groups = json.loads((ROOT/'docs/_data/grouped_downloads.json').read_text())
        catalog = {e['name']: e for e in yaml.safe_load((ROOT/'docs/_data/catalog.yml').read_text(encoding='utf-8'))}
        for group in groups[1:]:
            self.assertEqual(sorted(f['url'] for f in group['files']), sorted(f['download_url'] for f in catalog[group['name']]['files']))

if __name__ == '__main__':
    unittest.main()
