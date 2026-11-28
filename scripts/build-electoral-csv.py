"""Export complete contest CSVs while retaining verified GIS coverage statuses."""
from pathlib import Path
import argparse
import hashlib
import json
import re

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ['state','year','level','seat_no','constituency','candidate','party','votes',
          'result_status','result_issue','result_note','geometry_status','boundary_id',
          'boundary_edition','join_status','source_file','source_row','month',
          'Assembly_No','Poll_No','delim_id','undivided_ap']
KEY = ['source_file','source_row']


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def assemble(mapped, unmatched, nonterritorial, unresolved):
    """Unresolved spatial records annotate unmatched rows, never add duplicates."""
    mapped = mapped.drop(columns=['geometry'],errors='ignore').copy()
    unmatched = unmatched.copy()
    nonterritorial = nonterritorial.copy()
    unresolved = unresolved.drop(columns=['geometry'],errors='ignore').copy()
    for frame in [mapped, unmatched, nonterritorial, unresolved]:
        if frame.duplicated(KEY).any():
            raise ValueError('Duplicate source record')
    mapped['geometry_status'] = 'verified_polygon'
    mapped['result_issue'] = mapped.result_issue.fillna('')
    if mapped.result_issue.ne('').any():
        raise ValueError('Mapped winner has unresolved result')
    unmatched['geometry_status'] = 'not_available'
    unmatched['boundary_id'] = ''
    unmatched['boundary_edition'] = ''
    if len(unresolved):
        if unresolved.result_issue.fillna('').eq('').any():
            raise ValueError('Unresolved spatial record lacks a result issue')
        spatial = unresolved.set_index(KEY)
        target = unmatched.set_index(KEY)
        if not spatial.index.isin(target.index).all():
            raise ValueError('Unresolved spatial record absent from unmatched table')
        for field in ['state','year','level','seat_no','constituency','result_issue']:
            pd.testing.assert_series_equal(target.loc[spatial.index,field],spatial[field],check_dtype=False,check_names=False)
        for field in ['boundary_id','boundary_edition']:
            target.loc[spatial.index,field] = spatial[field]
        target.loc[spatial.index,'geometry_status'] = 'verified_polygon'
        unmatched = target.reset_index()
    nonterritorial['geometry_status'] = 'not_applicable_nonterritorial'
    nonterritorial['boundary_id'] = ''
    nonterritorial['boundary_edition'] = ''
    result = pd.concat([mapped,unmatched,nonterritorial],ignore_index=True).reindex(columns=FIELDS)
    if result.duplicated(KEY).any():
        raise ValueError('Contest appears in more than one result partition')
    bad = result.result_issue.fillna('').ne('')
    if not result.loc[bad,['candidate','party','votes']].isna().all().all():
        raise ValueError('Unresolved winner fields must be blank')
    has_boundary = result.boundary_id.fillna('').ne('')
    if not has_boundary.eq(result.geometry_status.eq('verified_polygon')).all():
        raise ValueError('Geometry status and boundary ID disagree')
    return result.sort_values(KEY).reset_index(drop=True)


def validate_source(result, source_dir, audit):
    traced = {}
    for filename, records in result.groupby('source_file'):
        path = source_dir/filename
        raw = pd.read_stata(path,convert_categoricals=False) if path.suffix=='.dta' else pd.read_csv(path,low_memory=False)
        expected = audit['source_audit'][filename]
        if len(raw)!=expected['source_rows'] or len(records)!=expected['contests']:
            raise ValueError('Source or contest count differs')
        selected = raw.iloc[records.source_row.astype(int).to_numpy()-1].reset_index(drop=True)
        records = records.reset_index(drop=True)
        if path.suffix=='.dta':
            prefix = 'pc' if 'pc_no' in raw else 'ac'
            names = dict(state='st_name',year='year',seat_no=prefix+'_no',constituency=prefix+'_name',
                         candidate='cand_name',party='partyabbre',votes='totvotpoll')
            groups = ['st_name','year',prefix+'_no']
        else:
            names = dict(state='State_Name',year='Year',seat_no='Constituency_No',constituency='Constituency_Name',
                         candidate='Candidate',party='Party',votes='Votes',month='month',Assembly_No='Assembly_No',Poll_No='Poll_No')
            groups = ['State_Name','Year','month','Assembly_No','Poll_No','Constituency_No']
        # Independently account for every raw constituency-election key.
        a = raw[groups].drop_duplicates()
        b = selected[groups]
        if b.duplicated().any() or len(a)!=len(b) or not a.merge(b,on=groups,how='outer',indicator=True)['_merge'].eq('both').all():
            raise ValueError('CSV does not account for every source contest')
        resolved = records.result_issue.fillna('').eq('')
        normalize=lambda value: re.sub('[^a-z0-9]','',str(value).lower())
        nota={'nota','noneoftheabove'}
        eligible=raw[~(raw[names['candidate']].map(normalize).isin(nota) | raw[names['party']].map(normalize).isin(nota))].copy()
        eligible['_votes']=pd.to_numeric(eligible[names['votes']],errors='coerce')
        maxima=eligible.groupby(groups,dropna=False)['_votes'].transform('max')
        eligible['_top']=eligible['_votes'].eq(maxima)
        statistics=eligible.groupby(groups,dropna=False).agg(
            candidate_count=('_votes','size'),known_votes=('_votes','count'),
            minimum_votes=('_votes','min'),maximum_votes=('_votes','max'),top_count=('_top','sum')).reset_index()
        checks=b.merge(statistics,on=groups,how='left',validate='one_to_one')
        unopposed=resolved & records.result_status.eq('unopposed')
        if unopposed.any():
            if (not checks.loc[unopposed,'candidate_count'].eq(1).all()
                    or not (records.loc[unopposed,'votes'].isna() | records.loc[unopposed,'votes'].eq(0)).all()
                    or not selected.loc[unopposed,names['candidate']].str.contains('uncontested',case=False,na=False).all()
                    or not all(field in selected for field in ['Position','N_Cand'])
                    or not selected.loc[unopposed,['Position','N_Cand']].eq(1).all().all()):
                raise ValueError('Unopposed outcome lacks source evidence')
        ordinary=resolved & ~unopposed
        if (not checks.loc[ordinary,'candidate_count'].eq(checks.loc[ordinary,'known_votes']).all()
                or not checks.loc[ordinary,'minimum_votes'].ge(0).all()
                or not checks.loc[ordinary,'maximum_votes'].gt(0).all()
                or not records.loc[ordinary,'votes'].eq(checks.loc[ordinary,'maximum_votes']).all()):
            raise ValueError('Published winner does not pass independent vote checks')
        correction=records.result_status.eq('verified_source_correction')
        # The existing reviewed Andipatti duplicate puts the real candidate at
        # source rank 2. Keep this exact exception separate from ordinary votes.
        for r in records[correction].itertuples():
            if not (filename=='All_States_AE.csv.gz' and r.source_row==341505 and r.year==2019
                    and r.seat_no==198 and r.candidate=='MAHARAJAN.A' and r.party=='DMK' and r.votes==87079):
                raise ValueError('Unreviewed source correction')
        unique=ordinary & ~correction
        if not checks.loc[unique,'top_count'].eq(1).all():
            raise ValueError('Published winner is not a unique highest-vote candidate')
        if 'Position' in selected:
            ranked=unique & selected.Position.notna()
            if not selected.loc[ranked,'Position'].eq(1).all():
                raise ValueError('Published winner disagrees with source rank')
        for target, original in names.items():
            mask = resolved if target in {'candidate','party','votes'} else pd.Series(True,index=records.index)
            left,right = records.loc[mask,target],selected.loc[mask,original]
            if target in {'year','seat_no','votes','month','Assembly_No','Poll_No'}:
                pd.testing.assert_series_equal(pd.to_numeric(left).astype(float),pd.to_numeric(right).astype(float),check_names=False,check_exact=True)
            else:
                pd.testing.assert_series_equal(left.fillna('').astype(str),right.fillna('').astype(str),check_names=False)
        traced[filename] = dict(source_rows=len(raw),contests=len(records),source_sha256=digest(path))
    return traced


def build(slug, input_dir, source_dir, output=None):
    folder = input_dir/slug
    read_spatial = lambda name: pq.read_table(folder/name).drop(['geometry']).to_pandas()
    mapped = read_spatial('winners.parquet')
    unresolved = read_spatial('unresolved-results.parquet')
    unmatched = pd.read_csv(folder/'unmatched.csv',low_memory=False,keep_default_na=False,na_values=[''])
    nonterritorial = pd.read_csv(folder/'nonterritorial-results.csv',low_memory=False,keep_default_na=False,na_values=[''])
    result = assemble(mapped,unmatched,nonterritorial,unresolved)
    audit = json.loads((folder/'audit.json').read_text(encoding='utf-8'))
    if len(result)!=audit['total_contests']:
        raise ValueError('Incomplete contest CSV')
    sources = validate_source(result,source_dir/slug,audit)
    path = output or folder/'results.csv'
    path.parent.mkdir(parents=True,exist_ok=True)
    result.to_csv(path,index=False,encoding='utf-8',lineterminator='\n')
    roundtrip = pd.read_csv(path,low_memory=False,keep_default_na=False,na_values=[''])
    pd.testing.assert_frame_equal(result.astype(object).fillna('').astype(str),roundtrip.astype(object).fillna('').astype(str),check_dtype=False)
    report = dict(collection=slug,contests=len(result),verified_winners=int(result.result_issue.fillna('').eq('').sum()),
        unresolved_results=int(result.result_issue.fillna('').ne('').sum()),
        geometry_status_counts=result.geometry_status.value_counts().to_dict(),
        earliest_year=float(result.year.min()),latest_year=float(result.year.max()),
        source_files=sources,csv=dict(filename=path.name,sha256=digest(path),bytes=path.stat().st_size),
        checks='Every source contest appears once; source names, years, seat codes, parties and votes checked; eligible vote maxima, unique winners and source ranks checked independently; unresolved winners blank; geometry IDs match verified GIS outputs; CSV round-trip checked.')
    (folder/'csv-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return report


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--collections',nargs='+',default=['tcpd','bhavnani'])
    parser.add_argument('--input-dir',type=Path,default=ROOT/'.cache/electoral-gis')
    parser.add_argument('--source-dir',type=Path,default=ROOT/'.cache/electoral-results')
    args = parser.parse_args()
    for slug in args.collections:
        print(json.dumps(build(slug,args.input_dir,args.source_dir),indent=2),flush=True)
