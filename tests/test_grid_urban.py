import importlib.util
import tempfile
import unittest
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

ROOT = Path(__file__).resolve().parents[1]


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / file)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


build = module('grid_build', 'build-grid-urban.py')
extract = module('power_extract', 'extract-power-grid.py')


class DataChecks(unittest.TestCase):
    def test_geojson_decoded_dates_and_nested_tags_preserve_values(self):
        original = pd.DataFrame({'osm_updated_utc':['2026-01-01T12:30:00+00:00'], 'tags_json':['{"voltage":"220000;110000","ref":"001"}']})
        decoded = pd.DataFrame({'osm_updated_utc':pd.to_datetime(['2026-01-01T12:30:00Z']), 'tags_json':[{'ref':'001','voltage':'220000;110000'}]})
        build.assert_attributes(original,decoded)
        decoded.at[0,'tags_json']={'ref':'1','voltage':'220000;110000'}
        with self.assertRaises(AssertionError):
            build.assert_attributes(original,decoded)

    def test_osm_types_and_relation_geometry(self):
        xml = '''<osm version="0.6" generator="fixture">
        <node id="1" lat="1" lon="1" version="1" timestamp="2026-01-01T00:00:00Z"><tag k="power" v="substation"/></node>
        <node id="2" lat="1" lon="2"/><node id="3" lat="2" lon="2"/><node id="4" lat="2" lon="1"/>
        <way id="10"><nd ref="1"/><nd ref="2"/><nd ref="3"/><nd ref="4"/><nd ref="1"/><tag k="power" v="line"/><tag k="voltage" v="220000;110000"/></way>
        <way id="11"><nd ref="1"/><nd ref="2"/><nd ref="3"/><nd ref="4"/><nd ref="1"/></way>
        <way id="12"><nd ref="1"/><nd ref="2"/><tag k="power" v="substation"/></way>
        <relation id="20"><member type="way" ref="11" role="outer"/><tag k="type" v="multipolygon"/><tag k="power" v="substation"/></relation>
        </osm>'''
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            source = path / 'source.osm'
            source.write_text(xml)
            frame, report = extract.extract(source, path / 'out', '2026-01-01')
            by_id = frame.set_index('feature_id')
            self.assertEqual(set(by_id.index), {'node/1', 'way/10', 'relation/20'})
            self.assertEqual(by_id.loc['way/10'].geometry.geom_type, 'LineString')
            self.assertEqual(by_id.loc['way/10'].voltage, '220000;110000')
            self.assertEqual(by_id.loc['relation/20'].geometry.geom_type, 'MultiPolygon')
            self.assertEqual(report['unassembled_count'], 1)

    def test_clipping_and_invalid_geometry_accounting(self):
        frame = gpd.GeoDataFrame([
            {'feature_id':'way/1','power':'line','voltage':'','geometry':shapely.LineString([(-1,1),(3,1)])},
            {'feature_id':'node/2','power':'substation','voltage':'110000','geometry':shapely.Point(10,10)},
            {'feature_id':'way/3','power':'substation','voltage':'','geometry':shapely.Polygon([(0,0),(2,2),(0,2),(2,0),(0,0)])},
        ], crs=4326)
        result, report, excluded = build.clean_power(frame,shapely.box(0,0,2,2))
        self.assertEqual(len(result),1)
        self.assertTrue(result.iloc[0].clipped_to_india)
        self.assertEqual(result.iloc[0].geometry.bounds,(0,1,2,1))
        self.assertEqual(result.iloc[0].voltage,'')
        self.assertEqual(report['input_features'],report['published_features']+len(excluded))

    def test_minor_lines_keep_way_geometry_and_cannot_reuse_legacy_cache(self):
        xml = '''<osm version="0.6">
        <node id="1" lat="1" lon="1"/><node id="2" lat="1" lon="2"/><node id="3" lat="2" lon="2"/>
        <node id="4" lat="0" lon="0"/><node id="5" lat="0" lon="1"/>
        <way id="10"><nd ref="4"/><nd ref="5"/><tag k="power" v="line"/></way>
        <way id="11"><nd ref="1"/><nd ref="2"/><nd ref="3"/><nd ref="1"/><tag k="power" v="minor_line"/><tag k="voltage" v="11000"/></way>
        <relation id="20"><member type="way" ref="11" role=""/><tag k="type" v="route"/><tag k="power" v="minor_line"/></relation>
        </osm>'''
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder);source=path/'source.osm';source.write_text(xml)
            legacy,_=extract.extract(source,path/'legacy','2026-11-27')
            self.assertEqual(legacy.feature_id.tolist(),['way/10'])
            with self.assertRaisesRegex(AssertionError,'different power tags'):
                extract.extract(source,path/'legacy','2026-11-27',True)
            frame,report=extract.extract(source,path/'expanded','2026-11-27',True)
            self.assertEqual(set(frame.feature_id),{'way/10','way/11'})
            self.assertEqual(frame.set_index('feature_id').loc['way/11'].geometry.geom_type,'LineString')
            self.assertEqual(report['unassembled_count'],1)
            result,_,_=build.clean_power(frame,shapely.box(0,0,3,3))
            self.assertEqual(result.set_index('feature_id').loc['way/11'].layer,'minor_distribution_lines')
            self.assertEqual(result.set_index('feature_id').loc['way/11'].voltage,'11000')

    def test_duplicate_source_ids_are_rejected(self):
        frame=gpd.GeoDataFrame([{'feature_id':'way/1','power':'minor_line','voltage':'','geometry':shapely.LineString([(0,0),(1,1)])}]*2,crs=4326)
        with self.assertRaisesRegex(AssertionError,'Duplicate OSM source IDs'):
            build.clean_power(frame,shapely.box(-1,-1,2,2))

    def test_minor_overlap_review_distinguishes_segments_from_crossings(self):
        common={'voltage':'','tags_json':'{"power":"minor_line"}'}
        frame=gpd.GeoDataFrame([
            dict(common,feature_id='way/1',power='line',geometry=shapely.LineString([(0,1),(4,1)])),
            dict(common,feature_id='way/2',power='minor_line',geometry=shapely.LineString([(4,1),(0,1)])),
            dict(common,feature_id='way/3',power='minor_line',geometry=shapely.LineString([(1,1),(2,1),(2,2)])),
            dict(common,feature_id='way/4',power='minor_line',geometry=shapely.LineString([(3,0),(3,2)])),
            dict(common,feature_id='way/5',power='minor_line',geometry=shapely.LineString([(0,1),(0,2)])),
        ],crs=4326)
        result,report,excluded=build.clean_power(frame,shapely.box(-1,-1,5,3))
        self.assertEqual(set(result.feature_id),{'way/1','way/4','way/5'})
        self.assertEqual(report['minor_overlap_candidates_withheld'],2)
        self.assertEqual(report['published_minor_shared_segment_pairs'],0)
        self.assertEqual({e['feature_id'] for e in excluded},{'way/2','way/3'})

    def test_topology_repair_preserves_boundary_and_rejects_shape_changes(self):
        touching = shapely.Polygon([(0,0),(1,0),(1,1),(2,1),(2,2),(1,2),(1,1),(0,1),(0,0)])
        fixed = build.polygon_repair(touching)
        self.assertTrue(fixed.is_valid)
        self.assertEqual(fixed.area,touching.area)
        self.assertEqual(shapely.hausdorff_distance(fixed.boundary,touching.boundary),0)
        with self.assertRaises(ValueError):
            build.polygon_repair(shapely.Polygon([(0,0),(2,2),(0,2),(2,0),(0,0)]))

    def test_reviewed_substation_duplicate_keeps_original_alias_tags(self):
        common = {'power':'substation','voltage':'','operator':'MSETCL','substation':'transmission',
                  'osm_version':1,'osm_updated_utc':'2026-01-01T00:00:00Z','tags_json':'{"power":"substation"}',
                  'geometry':shapely.box(0.2,0.2,0.8,0.8)}
        frame = gpd.GeoDataFrame([dict(common,feature_id='way/288035732'),dict(common,feature_id='way/1370244829')],crs=4326)
        result, report, excluded = build.clean_power(frame,shapely.box(0,0,1,1))
        self.assertEqual(result.feature_id.tolist(),['way/288035732'])
        self.assertIn('way/1370244829',result.iloc[0].source_aliases_json)
        self.assertEqual(report['duplicate_substation_polygons_removed'],1)
        self.assertEqual(excluded[0]['represented_by'],'way/288035732')

    def test_editions_are_immutable_and_unchanged_content_not_duplicated(self):
        old = {'id':'one','collection':'power','content_sha256':'abc'}
        self.assertEqual(build.retain_editions([old],[dict(old,id='two')]),[old])
        with self.assertRaises(AssertionError):
            build.retain_editions([old],[dict(old,content_sha256='changed')])

    def test_urban_themes_require_exact_india_ids_and_source_shapes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            gpkg = path/'source.gpkg'
            primary = gpd.GeoDataFrame([
                {'ID_UC_G0':1,'GC_CNT_GAD_2025':'India','GC_CNT_UNN_2025':'India','geometry':shapely.box(0,0,1000,1000)},
                {'ID_UC_G0':2,'GC_CNT_GAD_2025':'Nepal','GC_CNT_UNN_2025':'Nepal','geometry':shapely.box(2000,0,3000,1000)},
            ],crs='ESRI:54009')
            primary.to_file(gpkg,layer='GHSL_UCDB_THEME_GENERAL_CHARACTERISTICS_GLOBE_R2024A',driver='GPKG')
            bad_theme=primary.copy()
            bad_theme.loc[0,'ID_UC_G0']=99
            bad_theme.to_file(gpkg,layer='GHSL_UCDB_THEME_GHSL_GLOBE_R2024A',driver='GPKG')
            source=path/'source.zip'
            with zipfile.ZipFile(source,'w') as archive:
                archive.write(gpkg,'source.gpkg')
            work=path/'work';work.mkdir()
            with self.assertRaisesRegex(AssertionError,'Unmatched thematic rows'):
                build.select_urban(source,work)


if __name__ == '__main__':
    unittest.main()
