"""Checks for recent boundary preparation and framework-specific matching."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

import geopandas as gpd
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('recent', ROOT/'scripts/prepare-recent-electoral-boundaries.py')
recent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recent)
gis = recent.gis


class RecentBoundaryTests(unittest.TestCase):
    def fixture(self):
        frame = gpd.GeoDataFrame(dict(ST_CODE=['S03'], ST_NAME=['Assam'],
            AC_NO=[1], AC_NAME=['GOSSAIGAON']),
            geometry=[Polygon([(90,26),(91,27),(91,26),(90,27),(90,26)])], crs=4326)
        expected = dict(state_code='S03', state='assam', features=1,
                        build_id='ac-assam2023', mirror_url='https://example.com/source')
        return frame, expected

    def test_repairs_are_flagged_and_source_attributes_preserved(self):
        frame, expected = self.fixture()
        result, repairs = recent.prepare(frame, expected)
        self.assertFalse(frame.geometry.is_valid.all())
        self.assertTrue(result.geometry.is_valid.all())
        self.assertEqual(result.AC_NAME.tolist(), frame.AC_NAME.tolist())
        self.assertEqual(result.AC_NO.tolist(), frame.AC_NO.tolist())
        self.assertEqual(result.geometry_repaired.tolist(), [True])
        self.assertEqual(repairs, [dict(AC_NO=1, AC_NAME='GOSSAIGAON')])

    def test_wrong_state_duplicate_roster_and_empty_geometry_are_rejected(self):
        frame, expected = self.fixture()
        for field, value in [('ST_CODE','S25'),('ST_NAME','West Bengal'),('AC_NO',2),('AC_NO',1.5),('AC_NAME','')]:
            changed = frame.copy()
            changed[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                recent.prepare(changed, expected)
        with self.assertRaises(ValueError):
            recent.prepare(frame.loc[[0,0]].reset_index(drop=True), expected)
        frame.geometry = [Polygon()]
        with self.assertRaises(ValueError):
            recent.prepare(frame, expected)

    def test_new_reference_does_not_replace_older_frameworks_or_other_seats(self):
        b = object.__new__(gis.Boundaries)
        b.by_name = {}
        b.lookup = {}
        for edition, st, number, name in [
            ('ac-2014','assam',11,'Dholai'),('ac-assam2023','assam',11,'Mankachar'),
            ('ac-2014','westbengal',1,'Mekliganj'),('ac-wb2016','westbengal',1,'Mekliganj'),
            ('ac-2014','westbengal',2,'Mathabhanga'),('ac-wb2016','westbengal',2,'Mathabhanga')]:
            b.lookup[edition,st,number] = dict(boundary_edition=edition,boundary_name=name,boundary_seat=number)
        old = dict(state='Assam',level='AC',year=2024,delim_id=4,seat_no=11,constituency='Dholai')
        self.assertEqual(b.match(old)[0]['boundary_edition'],'ac-2014')
        new = {**old,'year':2026,'delim_id':5,'constituency':'Mankachar'}
        self.assertEqual(b.match(new)[0]['boundary_edition'],'ac-assam2023')
        for change in [{'year':2025},{'delim_id':4},{'delim_id':None},{'constituency':'Dholai'}]:
            self.assertIsNone(b.match({**new,**change})[0])
        wb = dict(state='West Bengal',level='AC',year=2016,delim_id=4,seat_no=1,constituency='Mekliganj')
        self.assertEqual(b.match(wb)[0]['boundary_edition'],'ac-wb2016')
        self.assertEqual(b.match({**wb,'year':2011})[0]['boundary_edition'],'ac-2014')
        self.assertEqual(b.match({**wb,'seat_no':2,'constituency':'Mathabhanga'})[0]['boundary_edition'],'ac-2014')
        self.assertIsNone(b.match({**wb,'delim_id':5})[0])

    def test_spelling_exception_is_scoped_to_numbered_source_boundary(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'assam.parquet'
            gpd.GeoDataFrame(dict(ST_NAME=['Assam'],AC_NO=[88],AC_NAME=['DIBRUGRAH'],
                name_variants=['DIBRUGARH']),geometry=[Polygon([(94,27),(95,27),(95,28),(94,27)])],crs=4326).to_parquet(path)
            b = gis.Boundaries({'ac-assam2023':path},reviewed_path=None)
            row = dict(state='Assam',level='AC',year=2026,delim_id=5,seat_no=88,constituency='Dibrugarh')
            self.assertIsNotNone(b.match(row)[0])
            for change in [{'seat_no':89},{'state':'West Bengal'},{'constituency':'Unrelated'}]:
                self.assertIsNone(b.match({**row,**change})[0])


if __name__ == '__main__':
    unittest.main()
