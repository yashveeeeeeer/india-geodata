import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point, Polygon

ROOT = Path(__file__).resolve().parents[1]


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT/'scripts'/f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gis = load_script('build-electoral-gis')
sage = load_script('build-sage-gis')


class ElectoralGISTests(unittest.TestCase):
    def test_geometry_repair_retains_polygonal_parts(self):
        repaired = gis.polygonal(Polygon([(75,20),(76,21),(76,20),(75,21),(75,20)]))
        self.assertTrue(repaired.is_valid)
        self.assertEqual(repaired.geom_type, 'MultiPolygon')
        self.assertGreater(repaired.area, 0)

    def test_matches_require_compatible_vintage_and_agreeing_names(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'boundary.parquet'
            gpd.GeoDataFrame({'state_ut_name':['Assam'], 'ls_seat_code':[5],
                'ls_seat_name':['Gauhati'], 'is_constituency':[True]},
                geometry=[Polygon([(91,26),(92,26),(92,27),(91,26)])], crs=4326).to_parquet(path)
            b = gis.Boundaries({'pc-2024':path})
            row = dict(state='Assam',year=2024,level='PC',seat_no=5,constituency='Guwahati')
            self.assertIsNotNone(b.match(row)[0])
            self.assertIsNone(b.match({**row,'constituency':'Silchar'})[0])
            self.assertIsNone(b.match({**row,'year':2004})[0])
            self.assertIsNone(b.match({**row,'level':'AC','year':2026})[0])
            self.assertIsNone(b.match({**row,'level':'AC','state':'West Bengal','year':2016})[0])
            rows = pd.DataFrame([{**row,'source_file':'fixture.csv','candidate':'Candidate A',
                'party':'Party A','votes':10,'result_issue':''},
                {**row,'year':2025,'source_file':'fixture.csv','candidate':'Candidate B',
                'party':'Party B','votes':12,'result_issue':''}])
            report = gis.write_package('fixture',rows,b,Path(temp),{})
            self.assertEqual(report['mapped_winners'],2)
            self.assertEqual(report['unique_boundaries'],1)
            frame = gpd.read_file(Path(temp)/'fixture/election-results.gpkg',layer='winners')
            self.assertEqual(frame.party.tolist(),['Party A','Party B'])

    def test_bad_votes_ties_and_nota_do_not_create_false_winners(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'GE_fixture.csv.gz'
            records = []
            for seat, votes in [(1,[10,8,20]),(2,[10,10,1]),(3,[10,-1,0]),(4,[10,None,0])]:
                for candidate, vote in zip(['A','B','NOTA'],votes):
                    records.append(dict(State_Name='Assam',Year=2024,month=6,Assembly_No=18,
                        Poll_No=0,Constituency_No=seat,Constituency_Name='Seat',
                        Candidate=candidate,Party=candidate,Votes=vote,DelimID=5))
            pd.DataFrame(records).to_csv(path,index=False)
            winners, audit = gis.winners(path,'fixture')
            self.assertEqual(winners.iloc[0].candidate,'A')
            self.assertTrue(winners.iloc[1:].candidate.isna().all())
            self.assertEqual(audit['contests_without_verified_winner'],3)

    def test_bhavnani_decimal_election_year_is_not_rounded(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'state.dta'
            pd.DataFrame(dict(st_name=['Bihar']*2,year=[2005,2005.1],ac_no=[1,1],
                ac_name=['Seat']*2,cand_name=['A','B'],partyabbre=['X','Y'],
                totvotpoll=[10,20])).to_stata(path,write_index=False)
            winners, _ = gis.winners(path,'bhavnani')
            self.assertEqual(len(winners),2)
            self.assertEqual(winners.year.tolist(),[2005,2005.1])

    def test_andhra_pradesh_numbering_depends_on_the_source(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'ac.parquet'
            gpd.GeoDataFrame({'state':['Andhra Pradesh']*2,'ac':[1,120],
                'ac_name':['Sirpur','Ichchapuram']},geometry=[
                    Polygon([(79,19),(80,19),(80,20),(79,19)]),
                    Polygon([(84,18),(85,18),(85,19),(84,18)])],crs=4326).to_parquet(path)
            b=gis.Boundaries({'ac-2014':path})
            row=dict(state='Andhra Pradesh',year=2014,level='AC',seat_no=1,delim_id=4)
            self.assertEqual(b.match({**row,'constituency':'Ichchapuram'})[0]['boundary_seat'],120)
            self.assertEqual(b.match({**row,'constituency':'Sirpur','undivided_ap':True})[0]['boundary_seat'],1)

    def test_sage_links_every_vote_and_flags_ties_missing_and_inconsistent_locations(self):
        with tempfile.TemporaryDirectory() as temp:
            source, out = Path(temp)/'source', Path(temp)/'output'
            source.mkdir()
            keys = dict(country=['India']*5,year=[2019]*5,NAME1=['State']*5,
                NAME2=['Seat']*5,NAME3=list('12345'),NAME3_b=[None]*5,NAME3_c=[None]*5)
            geometry = [Point(75,20),Point(76,20),Point(77,20),None,Point(79,20)]
            gpd.GeoDataFrame(keys,geometry=geometry,crs=4326).to_crs(3857).to_parquet(source/'sage-india-geometries-v5.parquet')
            votes=[]
            for i, amounts in enumerate([[10,5],[10,10],[10,-1],[10,5],[10,5]]):
                for name, amount in zip(['A','B'],amounts):
                    votes.append({**{k:v[i] for k,v in keys.items()},'candidate':name,'party':name,
                        'votes':amount,'total_votes':sum(amounts),
                        'latitude':None if i==3 else 20,'longitude':None if i==3 else (80 if i==4 else 75+i)})
            pd.DataFrame(votes).to_parquet(source/'sage-india-returns-v5.parquet')
            sage.build(source,out)
            report=json.loads((out/'audit.json').read_text())
            self.assertEqual(report['mapped_stations'],3)
            self.assertEqual(report['missing_locations'],1)
            self.assertEqual(report['rejected_coordinates'],1)
            frame=gpd.read_parquet(out/'polling-stations.parquet')
            self.assertEqual(frame.iloc[0].leading_candidate,'A')
            self.assertTrue(frame.iloc[1:].leading_candidate.isna().all())
            linked=pd.read_parquet(out/'candidate-votes.parquet')
            self.assertEqual(len(linked),10)
            self.assertEqual(linked.groupby('station_id').size().tolist(),[2]*5)


if __name__ == '__main__':
    unittest.main()
