"""Checks for statutory composition, period gates and historical identities."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('reorganisation',ROOT/'scripts/build-reorganisation-pc.py')
historical = importlib.util.module_from_spec(spec)
spec.loader.exec_module(historical)
gis = historical.gis


class ReorganisationTests(unittest.TestCase):
    def test_period_and_numbering_cannot_cross_the_state_split(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = {}
            for edition,number in [('pc-pre2000',12),('pc-post2000',8)]:
                path = Path(temp)/f'{edition}.parquet'
                gpd.GeoDataFrame(dict(state=['uttarpradesh'],pc=[number],pc_name=['Bareilly']),
                    geometry=[Polygon([(79,28),(80,28),(80,29),(79,28)])],crs=4326).to_parquet(path)
                paths[edition] = path
            boundary = gis.Boundaries(paths,reviewed_path=None)
            row = dict(state='Uttar Pradesh',level='PC',year=1999,seat_no=12,constituency='Bareilly',delim_id=3)
            self.assertEqual(boundary.match(row)[0]['boundary_edition'],'pc-pre2000')
            row.update(year=2004,seat_no=8)
            self.assertEqual(boundary.match(row)[0]['boundary_edition'],'pc-post2000')
            for change in [{'year':1971},{'year':1999},{'year':2000},{'year':2009},{'seat_no':12},{'delim_id':2},{'constituency':'Other'}]:
                self.assertIsNone(boundary.match({**row,**change})[0])

    def test_changed_memberships_follow_the_statutory_schedules(self):
        table = pd.read_csv(ROOT/'data/electoral/results/historical-reorganisation-pc-composition.csv',keep_default_na=False)
        def keys(edition,st,n):
            r = table[table.boundary_edition.eq(edition)&table.state.eq(st)&table.pc_no.eq(n)].iloc[0]
            return set(historical.assembly_keys(r.source_assembly_keys))
        self.assertEqual(keys('pc-pre2000','madhyapradesh',10)-keys('pc-post2000','madhyapradesh',10),{('S26',1),('S26',2)})
        self.assertEqual(keys('pc-post2000','uttarpradesh',8)-keys('pc-pre2000','uttarpradesh',12),{('S24',40)})
        self.assertEqual(keys('pc-post2000','uttarpradesh',78)-keys('pc-pre2000','uttarpradesh',82),{('S24',400)})
        self.assertEqual(keys('pc-post2000','uttarpradesh',80)-keys('pc-pre2000','uttarpradesh',84),{('S24',399)})
        self.assertIn(('S27',15),keys('pc-pre2000','bihar',29))
        self.assertNotIn(('S27',15),keys('pc-post2000','bihar',26))
        self.assertIn(('S27',44),keys('pc-post2000','jharkhand',9))
        self.assertNotIn(('S27',41),keys('pc-post2000','jharkhand',9))

    def test_reconstruction_rejects_identity_changes_and_duplicate_members(self):
        assembly = gpd.GeoDataFrame(dict(ST_CODE=['S04','S04'],AC_NO=[1,2],AC_NAME=['A','B']),
            geometry=[Polygon([(80,25),(81,25),(81,26),(80,25)]),Polygon([(81,25),(82,25),(82,26),(81,25)])],crs=4326)
        composition = pd.DataFrame([dict(boundary_edition='pc-pre2000',state='bihar',pc_no=1,
            source_assembly_keys='S04:1 S04:2',source_assembly_names='A|B',first_election_year=1977,last_election_year=1999)])
        provenance = dict(editions={'pc-pre2000':dict(first_year=1977,last_year=1999,states={'bihar':1})},expected_source_counts={'S04':2})
        self.assertEqual(len(historical.reconstruct(assembly,composition,provenance)),1)
        bad = composition.copy();bad.loc[0,'source_assembly_names'] = 'A|Wrong'
        with self.assertRaisesRegex(ValueError,'identity'):
            historical.reconstruct(assembly,bad,provenance)
        bad = composition.copy();bad.loc[0,'source_assembly_keys'] = 'S04:1 S04:1'
        with self.assertRaisesRegex(ValueError,'membership'):
            historical.reconstruct(assembly,bad,provenance)
        bad = composition.copy();bad.loc[0,'source_assembly_keys'] = 'S04:1';bad.loc[0,'source_assembly_names'] = 'A'
        with self.assertRaisesRegex(ValueError,'partition'):
            historical.reconstruct(assembly,bad,provenance)

    def test_reviewed_names_remain_scoped_to_assembly_edition_and_number(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'assembly.parquet'
            gpd.GeoDataFrame(dict(ST_CODE=['S20'],State=['Rajasthan'],AC_NO=[187],AC_NAME=['BIiara']),
                geometry=[Polygon([(73,26),(74,26),(74,27),(73,26)])],crs=4326).to_parquet(path)
            boundary = gis.Boundaries({'ac-pre2008':path},reviewed_path=None)
            row = dict(state='Rajasthan',level='AC',year=2003,seat_no=187,constituency='Bilara',delim_id=3)
            self.assertIsNotNone(boundary.match(row)[0])
            for change in [{'year':1972},{'delim_id':4},{'seat_no':188},{'state':'Gujarat'},{'level':'PC'}]:
                self.assertIsNone(boundary.match({**row,**change})[0])


if __name__ == '__main__':
    unittest.main()
