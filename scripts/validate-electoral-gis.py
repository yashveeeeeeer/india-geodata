"""Independently trace every mapped winner and verify the linked SAGE vote rows."""
from pathlib import Path
import json
import pandas as pd
import pyarrow.parquet as pq
import duckdb

base=Path('.cache/electoral-gis')
source=Path('.cache/electoral-results')
report={}
for slug in ['in-rolls','eci','tcpd','bhavnani']:
    d=pq.read_table(base/slug/'winners.parquet',columns=['result_id','source_file','source_row','candidate','party','votes','boundary_id']).to_pandas()
    assert d.result_id.is_unique
    counts={}
    for filename, group in d.groupby('source_file'):
        path=source/slug/filename
        original=pd.read_stata(path,convert_categoricals=False) if path.suffix=='.dta' else pd.read_csv(path,low_memory=False)
        selected=original.iloc[group.source_row.astype(int).to_numpy()-1].reset_index(drop=True)
        group=group.reset_index(drop=True)
        columns={'candidate':'cand_name','party':'partyabbre','votes':'totvotpoll'} if path.suffix=='.dta' else {'candidate':'Candidate','party':'Party','votes':'Votes'} if slug!='eci' else {k:k for k in ['candidate','party','votes']}
        for field, raw in columns.items():
            a,b=group[field],selected[raw]
            if field=='votes':
                assert a.astype(float).equals(b.astype(float)),(slug,filename,field)
            else:
                assert a.fillna('').astype(str).equals(b.fillna('').astype(str)),(slug,filename,field)
        counts[filename]=len(group)
    report[slug]={'winner_rows_traced_to_original_records':len(d),'files':counts}
    if slug=='eci': eci=d
    if slug=='in-rolls': recent=d[d.source_file=='GE_2024.csv.gz']
joined=eci.merge(recent,on='boundary_id',suffixes=('_eci','_recent'),validate='one_to_one')
assert len(joined)==542
assert joined.votes_eci.eq(joined.votes_recent).all()
assert joined.candidate_eci.str.strip().str.upper().eq(joined.candidate_recent.str.strip().str.upper()).all()
report['eci_inrolls_2024_crosscheck']={'matched_constituencies':542,'winner_name_disagreements':0,'vote_disagreements':0}
con=duckdb.connect()
con.execute("SET memory_limit='2GB'")
columns=pq.ParquetFile(source/'sage/sage-india-returns-v5.parquet').schema_arrow.names
field_list=','.join('"'+c+'"' for c in columns)
def fingerprint(path):
    return con.execute(f"SELECT count(*), bit_xor(hash({field_list})), sum(hash({field_list})::HUGEINT) FROM read_parquet('{path.as_posix()}')").fetchone()
original_fingerprint=fingerprint(source/'sage/sage-india-returns-v5.parquet')
assert original_fingerprint==fingerprint(base/'sage/candidate-votes.parquet')
report['sage']={'candidate_rows_verified_unchanged':original_fingerprint[0],'check':'Row count and two order-independent hashes of every original column; only station_id is added'}
con.close()
print(json.dumps(report,indent=2))
Path('data/electoral/results/gis-verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
