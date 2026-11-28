"""Checks for historical constituency reconstruction and vintage-safe joins."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[1]


def script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT/'scripts'/f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


historical = script('build-historical-pc')
gis = historical.gis


class HistoricalPCTests(unittest.TestCase):
    def fixture(self):
        assembly = gpd.GeoDataFrame(dict(ST_CODE=['S25']*3, AC_NO=[1,2,3],
            AC_NAME=['A','B','C'], PC_NO_1=[99,99,0], PC_NAME=['Wrong']*3),
            geometry=[Polygon([(80+i,20),(81+i,20),(81+i,21),(80+i,21)]) for i in range(3)], crs=4326)
        composition = pd.DataFrame([
            dict(state_code='S25',state='westbengal',pc_no=1,pc_name='First',
                 assembly_numbers='1 2',assembly_names='A|B',pdf_page=568),
            dict(state_code='S25',state='westbengal',pc_no=2,pc_name='Second',
                 assembly_numbers='3',assembly_names='C',pdf_page=568)])
        states = {'S25':dict(state='westbengal',parliamentary_count=2,assembly_count=3)}
        return assembly, composition, states

    def test_union_uses_verified_composition_and_ignores_bad_parent_fields(self):
        a, c, s = self.fixture()
        result, membership = historical.reconstruct(a,c,s)
        self.assertEqual(len(result),2)
        self.assertTrue(result.geometry.is_valid.all())
        self.assertEqual(result.iloc[0].geometry.area,2)
        self.assertEqual(membership.verified_pc_no.tolist(),[1,1,2])
        self.assertTrue(membership.parent_number_disagrees.all())

    def test_incomplete_and_duplicate_membership_are_rejected(self):
        a, c, s = self.fixture()
        c.loc[0,['assembly_numbers','assembly_names']] = ['1','A']
        with self.assertRaisesRegex(ValueError,'partition'):
            historical.reconstruct(a,c,s)
        c.loc[0,['assembly_numbers','assembly_names']] = ['1 3','A|C']
        with self.assertRaisesRegex(ValueError,'partition'):
            historical.reconstruct(a,c,s)

    def test_changed_source_identity_is_rejected(self):
        a, c, s = self.fixture()
        a.loc[0,'AC_NAME'] = 'Different'
        with self.assertRaisesRegex(ValueError,'identity'):
            historical.reconstruct(a,c,s)

    def test_historical_names_and_west_bengal_vintage_are_scoped(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'historical.parquet'
            gpd.GeoDataFrame(dict(state=['westbengal','maharashtra'],pc=[1,42],
                pc_name=['Cooch Behar','Poona'],name_variants=['','Pune']),
                geometry=[Polygon([(88,26),(89,26),(89,27),(88,26)])]*2,
                crs=4326).to_parquet(path)
            b=gis.Boundaries({'pc-pre2008':path},reviewed_path=None)
            row=dict(state='West Bengal',year=1977,level='PC',seat_no=1,
                     constituency='Cooch Behar',delim_id=3)
            self.assertEqual(b.match(row)[0]['boundary_edition'],'pc-pre2008')
            for change in [{'year':1971},{'year':2009},{'delim_id':2}]:
                self.assertIsNone(b.match({**row,**change})[0])
            row.update(state='Maharashtra',seat_no=42,constituency='Pune')
            self.assertIsNotNone(b.match(row)[0])
            self.assertIsNone(b.match({**row,'seat_no':1})[0])
            self.assertIsNone(b.match({**row,'level':'AC'})[0])

    def test_nandurbar_code_correction_is_limited_to_reviewed_source_row(self):
        b=object.__new__(gis.Boundaries)
        b.lookup={('pc-pre2008','maharashtra',15):dict(boundary_name='Nandurbar',boundary_seat=15)}
        b.by_name={}
        row=dict(state='Maharashtra',year=1981,level='PC',seat_no=51,
                 constituency='NANDRBAR(ST)',delim_id=3,source_file='All_States_GE.csv.gz',
                 source_row=81507,Poll_No=1,candidate='G.M.HODLYA',party='INC',votes=188550)
        self.assertEqual(b.match(row)[0]['boundary_seat'],15)
        for field,value in [('year',1980),('source_row',81508),('votes',188551),('candidate','Other')]:
            self.assertIsNone(b.match({**row,field:value})[0])


if __name__ == '__main__':
    unittest.main()
