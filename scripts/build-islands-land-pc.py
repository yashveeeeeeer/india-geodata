"""Build two fixed OSM coastline footprints without altering source coordinates.

Requires geopandas, shapely and pyarrow. Inputs and derivative data are ODbL.
"""
import argparse
import hashlib
import json
from pathlib import Path
import geopandas as gpd
import pandas as pd
from shapely import union_all

EDITION='historical-pc-islands-land-2026'
STEM='india-pc-islands-land-2026'
def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=Path(__file__).resolve().parent)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--existing-registry',type=Path)
    args=p.parse_args()
    provenance=json.loads((args.evidence/'provenance.json').read_text(encoding='utf-8'))
    assert provenance['edition']==EDITION
    records=[];lineage=[]
    for region,state_code,state,expected_count in [('andaman-nicobar','U01','Andaman & Nicobar Islands',292),('lakshadweep','U06','Lakshadweep',32)]:
        filename=f'source-{region}-osm-land.parquet';path=args.evidence/filename
        assert digest(path)==provenance['inputs'][filename]['sha256'],filename
        raw=gpd.read_parquet(path)
        assert raw.crs.equals(4326,ignore_axis_order=True) and raw.is_valid.all() and not raw.is_empty.any()
        keep=raw[raw.FID.ne(115221)].copy() if region=='andaman-nicobar' else raw.copy()
        assert len(keep)==expected_count
        raw_by_fid=raw.set_index('FID').geometry
        assert all(row.geometry.equals_exact(raw_by_fid.loc[row.FID],0) for row in keep.itertuples())
        geom=union_all(keep.geometry)
        assert geom.is_valid and not geom.is_empty
        for row in raw.itertuples():
            lineage.append({'state_code':state_code,'pc_no':1,'source_file':filename,'FID':int(row.FID),'retained':bool(row.FID in set(keep.FID)),'exclusion_reason':'Little Coco Island, Myanmar' if row.FID==115221 else ''})
        records.append({'state_code':state_code,'state':state,'pc_no':1,'pc_name':state,
            'identity_reference':2004,'verified_election_year':2004,'geometry_vintage':2026,
            'source_snapshot_utc':provenance['source_snapshot_utc'],'fixed_boundary_series':True,
            'geometry_status':'current mapped coastline research footprint; minor islets incomplete',
            'source_feature_count':len(keep),'boundary_edition':EDITION,'license':'ODbL-1.0',
            'source_credit':'OpenStreetMap contributors','geometry':geom})
    frame=gpd.GeoDataFrame(records,crs=4326)
    assert len(frame)==2 and frame[['state_code','pc_no']].duplicated().sum()==0
    assert frame.geometry.iloc[0].disjoint(frame.geometry.iloc[1])
    frame['area_km2']=frame.to_crs(6933).area/1e6
    args.output.mkdir(parents=True,exist_ok=True)
    frame.to_parquet(args.output/(STEM+'.parquet'),index=False)
    frame.to_file(args.output/(STEM+'.geojson'),driver='GeoJSON')
    pd.DataFrame(lineage).to_csv(args.output/'lineage.csv',index=False)
    prepared=frame.copy()
    prepared['region_id']=EDITION+':'+prepared.state_code+':1'
    prepared['source_id']='1';prepared['region_name']=prepared.pc_name;prepared['state_name']=prepared.state
    prepared['geometry_repaired']=False;prepared['status']='computed'
    entry={'id':EDITION,'level':'PC','region':'Andaman & Nicobar Islands; Lakshadweep','label':provenance['label'],
        'vintage':'2004 whole-UT identities; OSM land snapshot 28 November 2026',
        'identity_reference':2004,'geometry_vintage':2026,'source_snapshot_utc':provenance['source_snapshot_utc'],
        'fixed_boundary_series':True,'license':'ODbL-1.0; Copyright OpenStreetMap contributors',
        'source_url':provenance['original_archive']['url'],
        'caution':'Current mapped land footprint; minor islets and tidal features incomplete. Not a 2004 coastline or certified boundary.',
        'available':True,'prepared_file':EDITION+'.parquet','rows':2,'computed_regions':2,'bounds':prepared.total_bounds.tolist()}
    geomdir=args.output/'geometry';geomdir.mkdir(exist_ok=True)
    prepared.to_parquet(geomdir/entry['prepared_file'],index=False)
    entry['prepared_sha256']=digest(geomdir/entry['prepared_file'])
    existing=[]
    if args.existing_registry:
        existing=json.loads(args.existing_registry.read_text(encoding='utf-8'))['editions']
        assert EDITION not in {x['id'] for x in existing}
        for item in existing:item['reuse_original_level']='unchanged'
    (geomdir/'editions.json').write_text(json.dumps({'editions':[*existing,entry]},indent=2)+'\n',encoding='utf-8')
    monthly=args.output/'monthly-geometry';monthly.mkdir(exist_ok=True)
    prepared.to_parquet(monthly/entry['prepared_file'],index=False)
    (monthly/'editions.json').write_text(json.dumps({'editions':[entry]},indent=2)+'\n',encoding='utf-8')
    receipt={'edition':entry,'code_sha256':digest(__file__),'provenance_sha256':digest(args.evidence/'provenance.json'),
        'boundary_files':{x.name:digest(x) for x in args.output.glob(STEM+'.*')},
        'lineage_sha256':digest(args.output/'lineage.csv'),'boundary_review':'passed_for_stated_fixed_land_scope',
        'nightlights_status':'not_built_by_this_script'}
    (args.output/'boundary-build.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(frame.drop(columns='geometry')[['state_code','pc_no','source_feature_count','area_km2']].to_string(index=False))
if __name__=='__main__':main()
