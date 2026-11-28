import importlib.util
import json
import sqlite3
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
review = load_script('review-electoral-joins')


class ElectoralGISTests(unittest.TestCase):
    def test_dadra_merger_preserves_extent_but_not_the_old_seat_code(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'pc.parquet'
            gpd.GeoDataFrame(dict(ST_NAME=['DADRA & NAGAR HAVELI'],PC_CODE=[1],PC_NAME=['DADRA & NAGAR HAVELI']),
                geometry=[Polygon([(73,20),(74,20),(74,21),(73,20)])],crs=4326).to_parquet(path)
            boundary=gis.Boundaries({'pc-2019':path},reviewed_path=None)
            row=dict(state='Dadra and Nagar Haveli',year=2019,level='PC',seat_no=1,
                     constituency='DADRA AND NAGAR HAVELI',delim_id=4)
            self.assertEqual(boundary.match(row)[0]['boundary_seat'],1)
            self.assertEqual(boundary.match({**row,'year':2014,'constituency':'DADAR & NAGAR HAVELI'})[0]['boundary_seat'],1)
            row.update(state='Dadra & Nagar Haveli And Daman & Diu',year=2021,seat_no=2)
            self.assertEqual(boundary.match(row)[0]['boundary_id'],'pc-2019:dadranagarhaveli:1')
            for change in [{'year':2019},{'year':2020},{'seat_no':1},{'constituency':'Daman and Diu'},{'level':'AC'}]:
                self.assertIsNone(boundary.match({**row,**change})[0])

    def test_sangha_is_retained_without_geometry_and_not_counted_as_a_missing_boundary(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            path=root/'sikkim.parquet'
            gpd.GeoDataFrame(dict(state=['Sikkim']*2,ac=[31,32],
                ac_name=['Lachen Mangan','Sangha']),geometry=[
                    Polygon([(88,27),(89,27),(89,28),(88,27)])]*2,crs=4326).to_parquet(path)
            boundary=gis.Boundaries({'ac-2014':path},reviewed_path=None)
            row=dict(state='Sikkim',year=2019,level='AC',seat_no=32,constituency='Sangha',
                candidate='Sonam Lama',party='SKM',votes=1488,result_issue='',
                source_file='source.csv',source_row=1)
            for change in [{'state':'Assam'},{'level':'PC'},{'seat_no':31},{'constituency':'Different'}]:
                self.assertFalse(gis.is_nonterritorial({**row,**change}))
            rows=pd.DataFrame([row,{**row,'year':2020,'candidate':None,'party':None,
                'votes':None,'result_issue':'ambiguous result','source_row':2},
                {**row,'seat_no':31,'constituency':'Lachen Mangan','source_row':3},
                {**row,'constituency':'Different','source_row':4}])
            report=gis.write_package('fixture',rows,boundary,root,{})
            self.assertEqual(report['mapped_winners'],1)
            self.assertEqual(report['nonterritorial_contests'],2)
            self.assertEqual(report['nonterritorial_winners'],1)
            self.assertEqual(report['territorial_contests_without_geometry'],1)
            self.assertEqual(report['unmatched_contests'],1)
            self.assertEqual(report['total_contests'],report['mapped_winners']+
                report['nonterritorial_contests']+report['unmatched_contests'])
            kept=pd.read_csv(root/'fixture/nonterritorial-results.csv')
            self.assertEqual(kept.iloc[0].candidate,'Sonam Lama')
            self.assertEqual(kept.iloc[0].votes,1488)
            self.assertTrue(kept.iloc[1][['candidate','party','votes']].isna().all())
            self.assertTrue(kept.boundary_id.isna().all())
            self.assertTrue(kept.geometry_status.eq('not_applicable_nonterritorial').all())
            self.assertTrue(kept.geography_source.eq(gis.SANGHA_SOURCE).all())
            with sqlite3.connect(root/'fixture/election-results.gpkg') as conn:
                self.assertEqual(conn.execute('SELECT count(*) FROM nonterritorial_results').fetchone()[0],2)
                self.assertEqual(conn.execute("SELECT data_type FROM gpkg_contents WHERE table_name='nonterritorial_results'").fetchone()[0],'attributes')
                self.assertEqual(conn.execute("SELECT count(*) FROM gpkg_geometry_columns WHERE table_name='nonterritorial_results'").fetchone()[0],0)
                self.assertEqual(conn.execute('SELECT count(*) FROM boundaries WHERE boundary_seat=32').fetchone()[0],0)
            conn.close()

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
                'party':'Party B','votes':12,'result_issue':''},
                {**row,'year':2026,'source_file':'fixture.csv','candidate':None,
                'party':None,'votes':None,'result_issue':'ambiguous result'}])
            report = gis.write_package('fixture',rows,b,Path(temp),{})
            self.assertEqual(report['mapped_winners'],2)
            self.assertEqual(report['unique_boundaries'],1)
            self.assertEqual(report['unresolved_results_with_geometry'],1)
            self.assertEqual(report['contests_without_geometry'],0)
            frame = gpd.read_file(Path(temp)/'fixture/election-results.gpkg',layer='winners')
            self.assertEqual(frame.party.tolist(),['Party A','Party B'])
            pending=gpd.read_file(Path(temp)/'fixture/election-results.gpkg',layer='unresolved_results')
            self.assertEqual(len(pending),1)
            self.assertTrue(pending[['candidate','party','votes']].isna().all().all())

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
            pc=Path(temp)/'All_States_GE.csv.gz'
            pd.DataFrame([dict(State_Name='Andhra_Pradesh',Year=year,month=5,
                Assembly_No=16,Poll_No=0,Constituency_No=number,Constituency_Name='Aruku',
                Candidate='A',Party='P',Votes=100,Position=1,DelimID=4)
                for year,number in [(2014,18),(2019,1)]]).to_csv(pc,index=False)
            results,_=gis.winners(pc,'tcpd')
            self.assertEqual(results.undivided_ap.tolist(),[True,False])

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

    def test_reorganisation_numbers_and_recent_exceptions(self):
        b = object.__new__(gis.Boundaries)
        b.by_name = {}
        b.lookup = {}
        fixtures = [
            ('pc-2019','andhrapradesh',18,'Aruku'),
            ('ac-pre2008','bihar',147,'Sultanganj'),
            ('ac-pre2008','jharkhand',1,'Rajmahal'),
            ('ac-pre2008','jharkhand',19,'Kodarma'),
            ('ac-pre2008','madhyapradesh',87,'Jabalpur'),
            ('ac-pre2008','chhattisgarh',1,'Manendragarh'),
            ('ac-pre2008','uttarpradesh',1,'Seohara'),
            ('ac-2014','westbengal',49,'Manickchak'),
            ('ac-2014','assam',11,'Dholai'),
        ]
        for edition, st, number, name in fixtures:
            b.lookup[edition,st,number] = dict(boundary_name=name,boundary_seat=number)
        cases = [
            ('Andhra Pradesh',2019,'PC',1,'Aruku',4,18),
            ('Andhra Pradesh',2009,'PC',18,'Aruku',4,18),
            ('Bihar',1995,'AC',165,'Sultanganj',3,147),
            ('Bihar',2000,'AC',147,'Rajmahal',3,1),
            ('Bihar',1995,'AC',262,'Kodarma',3,19),
            ('Madhya Pradesh',1993,'AC',177,'Jabalpur',3,87),
            ('Madhya Pradesh',1993,'AC',87,'Manendragarh',3,1),
            ('Uttar Pradesh',1996,'AC',17,'Seohara',3,1),
            ('West Bengal',2026,'AC',49,'Manikchak',4,49),
            ('Assam',2024,'AC',11,'Dholai',4,11),
        ]
        for st, year, level, number, name, delim, expected in cases:
            with self.subTest(state=st,year=year,number=number):
                row=dict(state=st,year=year,level=level,seat_no=number,constituency=name,delim_id=delim)
                self.assertEqual(b.match(row)[0]['boundary_seat'],expected)
                self.assertIsNone(b.match({**row,'constituency':'Unrelated'})[0])
        self.assertIsNone(b.match(dict(state='Uttar Pradesh',year=1996,level='AC',seat_no=1,constituency='Uttarkashi',delim_id=3))[0])
        self.assertIsNone(b.match(dict(state='Assam',year=2026,level='AC',seat_no=11,constituency='Dholai',delim_id=5))[0])
        self.assertEqual(gis.seat_name('Rajpur (S.T.)'),gis.seat_name('Rajpur'))
        b.lookup['ac-2014','andhrapradesh',286]=dict(boundary_name='Tirupati',boundary_seat=286)
        tirupati=dict(state='Andhra Pradesh',year=2015,level='AC',seat_no=48,
            constituency='Tirupati',delim_id=4,Poll_No=1,source_file='All_States_AE.csv.gz')
        self.assertEqual(b.match(tirupati)[0]['boundary_seat'],286)
        self.assertIsNone(b.match({**tirupati,'source_file':'different.csv'})[0])

    def test_uncontested_outcome_requires_source_declaration(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'AE_fixture.csv.gz'
            rows=[]
            for seat,candidate in [(1,'A ( Uncontested )'),(2,'B')]:
                rows.append(dict(State_Name='Arunachal Pradesh',Year=2024,month=6,Assembly_No=11,
                    Poll_No=0,Constituency_No=seat,Constituency_Name='Seat',Candidate=candidate,
                    Party='Party',Votes=None,DelimID=4,Position=1,N_Cand=1))
            pd.DataFrame(rows).to_csv(path,index=False)
            results,_=gis.winners(path,'fixture')
            self.assertEqual(results.iloc[0].result_status,'unopposed')
            self.assertEqual(results.iloc[0].candidate,'A ( Uncontested )')
            self.assertTrue(pd.isna(results.iloc[0].votes))
            self.assertEqual(results.iloc[1].result_status,'unresolved')

    def test_name_corroboration_rejects_different_winner_and_duplicate_evidence(self):
        class Boundary:
            def match(self, row):
                if row['constituency']=='Seat':
                    return dict(boundary_name='Seat',boundary_id='ac-pre2008:state:1'),''
                return None,'name mismatch: boundary is Seat'
        row=dict(state='State',year=1995,level='AC',seat_no=1,candidate='A',party='P',
            votes=100,result_issue='',source_file='source.csv',source_row=1,constituency='')
        other={**row,'source_file':'other.dta','source_row':2,'constituency':'Seat'}
        frames={'tcpd':pd.DataFrame([row]),'bhavnani':pd.DataFrame([other])}
        self.assertEqual(len(review.corroborate(frames,Boundary())),1)
        frames['bhavnani']=pd.DataFrame([{**other,'candidate':'Different'}])
        self.assertTrue(review.corroborate(frames,Boundary()).empty)
        frames['bhavnani']=pd.DataFrame([other,other])
        self.assertTrue(review.corroborate(frames,Boundary()).empty)

    def test_andipatti_duplicate_is_corrected_only_for_the_verified_records(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'All_States_AE.csv.gz'
            rows=[dict(State_Name='Tamil_Nadu',Year=2019,month=None,Assembly_No=15,Poll_No=1,
                Constituency_No=198,Constituency_Name='ANDIPATTI',Candidate=name,Party=party,
                Votes=votes,Position=position,DelimID=4) for name,party,votes,position in [
                ('07/03/22','DMK',87079,1),('MAHARAJAN.A','DMK',87079,2),('LOGIRAJAN.A','ADMK',74756,3)]]
            pd.DataFrame(rows).to_csv(path,index=False)
            result,_=gis.winners(path,'tcpd')
            self.assertEqual(result.iloc[0].candidate,'MAHARAJAN.A')
            self.assertEqual(result.iloc[0].source_row,2)
            self.assertEqual(result.iloc[0].result_status,'verified_source_correction')
            rows[0]['Candidate']='Another real candidate'
            pd.DataFrame(rows).to_csv(path,index=False)
            result,_=gis.winners(path,'tcpd')
            self.assertEqual(result.iloc[0].result_status,'unresolved')


if __name__ == '__main__':
    unittest.main()
