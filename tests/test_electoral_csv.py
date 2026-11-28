import importlib.util
from pathlib import Path
import unittest
import tempfile
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('electoral_csv',ROOT/'scripts/build-electoral-csv.py')
tables=importlib.util.module_from_spec(spec)
spec.loader.exec_module(tables)


class ElectoralCSVTests(unittest.TestCase):
    def records(self):
        row=dict(state='Bihar',year=2005.1,level='AC',seat_no=1,constituency='Example',
            candidate='Candidate',party='Party',votes=123,result_status='highest_votes',result_issue='',
            source_file='source.csv',source_row=1,boundary_id='ac:1',boundary_edition='ac')
        mapped=pd.DataFrame([row])
        issue={**row,'source_row':3,'candidate':None,'party':None,'votes':None,
               'result_status':'unresolved','result_issue':'missing candidate votes'}
        unmatched=pd.DataFrame([{**row,'source_row':2},issue]).drop(columns=['boundary_id','boundary_edition'])
        nonterritorial=pd.DataFrame([{**row,'state':'Sikkim','constituency':'Sangha','seat_no':32,'source_row':4}])
        unresolved=pd.DataFrame([issue])
        return mapped,unmatched,nonterritorial,unresolved

    def test_complete_csv_retains_unmapped_and_nonterritorial_results_without_double_counting(self):
        result=tables.assemble(*self.records()).set_index('source_row')
        self.assertEqual(len(result),4)
        self.assertEqual(result.loc[2,'geometry_status'],'not_available')
        self.assertEqual(result.loc[2,'candidate'],'Candidate')
        self.assertEqual(result.loc[2,'boundary_id'],'')
        self.assertEqual(result.loc[3,'geometry_status'],'verified_polygon')
        self.assertTrue(result.loc[3,['candidate','party','votes']].isna().all())
        self.assertEqual(result.loc[4,'geometry_status'],'not_applicable_nonterritorial')
        self.assertEqual(result.loc[4,'boundary_id'],'')
        self.assertTrue(result.year.eq(2005.1).all())

    def test_inconsistent_partitions_cannot_be_published(self):
        mapped,unmatched,nonterritorial,unresolved=self.records()
        unmatched.loc[0,'source_row']=1
        with self.assertRaisesRegex(ValueError,'more than one'):
            tables.assemble(mapped,unmatched,nonterritorial,unresolved)
        mapped,unmatched,nonterritorial,unresolved=self.records()
        unresolved.loc[0,'source_row']=99
        with self.assertRaisesRegex(ValueError,'absent from unmatched'):
            tables.assemble(mapped,unmatched,nonterritorial,unresolved)

    def test_source_trace_alone_cannot_approve_a_losing_candidate(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            raw=pd.DataFrame([dict(State_Name='Example',Year=2020,month=1,Assembly_No=1,Poll_No=0,
                Constituency_No=1,Constituency_Name='Seat',Candidate='Candidate',Party='A',Votes=123,Position=2),
                dict(State_Name='Example',Year=2020,month=1,Assembly_No=1,Poll_No=0,
                Constituency_No=1,Constituency_Name='Seat',Candidate='Other',Party='B',Votes=150,Position=1)])
            raw.to_csv(root/'example.csv',index=False)
            wrong=pd.DataFrame([dict(state='Example',year=2020,month=1,Assembly_No=1,Poll_No=0,
                seat_no=1,constituency='Seat',candidate='Candidate',party='A',votes=123,
                source_file='example.csv',source_row=1,result_issue='',result_status='highest_votes')])
            with self.assertRaisesRegex(ValueError,'independent vote checks'):
                tables.validate_source(wrong,root,{'source_audit':{'example.csv':{'source_rows':2,'contests':1}}})


if __name__=='__main__':unittest.main()
