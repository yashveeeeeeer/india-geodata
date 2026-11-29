"""Build fixed SWBD land footprints with independently checked source-ring topology.

No coastline is traced or fitted. Source SHP coordinates are preserved, except
values already within 1e-10 degree of an integer tile edge are set to that edge.
Independent SHP binary parsing checks ring coordinates and even-odd nesting.
"""
from pathlib import Path
import argparse,hashlib,json,struct,zipfile,warnings
import numpy as np
import geopandas as gpd
import pyogrio
import shapely
from shapely.geometry import Polygon,box

def raw_rings(path):
 with zipfile.ZipFile(path) as z:
  names=[x for x in z.namelist() if x.lower().endswith('.shp')];assert len(names)==1
  data=z.read(names[0])
 assert struct.unpack('>i',data[:4])[0]==9994
 records=[];pos=100
 while pos<len(data):
  num,size=struct.unpack('>ii',data[pos:pos+8]);rec=data[pos+8:pos+8+size*2];pos+=8+size*2
  typ=struct.unpack('<i',rec[:4])[0]
  if typ==0:records.append([]);continue
  assert typ in [5,15,25],typ
  npart,npoint=struct.unpack('<ii',rec[36:44]);parts=np.frombuffer(rec,dtype='<i4',count=npart,offset=44).tolist()+[npoint]
  xy=np.frombuffer(rec,dtype='<f8',count=npoint*2,offset=44+npart*4).reshape(npoint,2).copy()
  rings=[xy[parts[i]:parts[i+1]] for i in range(npart)]
  assert all(np.array_equal(r[0],r[-1]) for r in rings)
  records.append(rings)
 assert pos==len(data)
 return records

def sorted_coordinate_hash(xy):
 order=np.lexsort((xy[:,1],xy[:,0]))
 return hashlib.sha256(xy[order].astype('<f8').tobytes()).hexdigest()

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--source-dir',type=Path,default=Path(__file__).resolve().parent/'swbd');parser.add_argument('--output-dir',type=Path,default=Path(__file__).resolve().parent/'verified-swbd');args=parser.parse_args();out=args.output_dir;out.mkdir(parents=True,exist_ok=True)
 pyogrio.set_gdal_config_options({'OGR_ORGANIZE_POLYGONS':'DEFAULT'})
 records=[];tiles=[];audits=[];coordinate_shift=0.;changed=0
 for path in sorted(args.source_dir.glob('*.zip')):
  with warnings.catch_warnings():
   warnings.filterwarnings('ignore',message='Measured .* geometry types are not supported.*')
   g=gpd.read_file('zip://'+str(path))
  g.geometry=shapely.force_2d(g.geometry.to_numpy())
  facc=next(c for c in g.columns if c.lower()=='facc_code')
  raw=raw_rings(path);assert len(raw)==len(g)
  x,y=int(path.name[1:4]),int(path.name[5:7]);tilebox=box(x,y,x+1,y+1)
  for i,(rings,geom) in enumerate(zip(raw,g.geometry)):
   assert rings and geom.is_valid,(path.name,i,shapely.is_valid_reason(geom))
   rawxy=np.concatenate(rings);gdalxy=shapely.get_coordinates(geom)
   assert len(rawxy)==len(gdalxy),(path.name,i,'coordinate count')
   rawhash=sorted_coordinate_hash(rawxy);gdalhash=sorted_coordinate_hash(gdalxy)
   assert rawhash==gdalhash,(path.name,i,'changed coordinates')
   ps=[Polygon(r) for r in rings];assert all(p.is_valid for p in ps),(path.name,i,'invalid standalone ring')
   independent=shapely.symmetric_difference_all(ps)
   assert geom.equals(independent),(path.name,i,'ring parity mismatch')
   audits.append({'tile':path.name,'record':i,'facc_code':str(g.iloc[i][facc]),'source_ring_count':len(rings),'source_coordinate_count':len(rawxy),'organized_valid':True,'raw_coordinate_hash':rawhash,'organized_coordinate_hash':gdalhash,'raw_binary_evenodd_equal':True})
  # A union before ring organization can hide the original nested-shell defect.
  water=g[g[facc]=='BA040'].geometry.union_all();assert not water.is_empty and water.is_valid
  before=shapely.get_coordinates(water)
  def edge_snap(xy):return np.where(abs(xy-np.rint(xy))<=1e-10,np.rint(xy),xy)
  after=edge_snap(before);delta=np.abs(after-before)
  changed+=int(np.any(delta>0,axis=1).sum());coordinate_shift=max(coordinate_shift,float(delta.max(initial=0)))
  water=shapely.transform(water,edge_snap);assert water.is_valid
  land=tilebox.difference(water);assert land.is_valid
  tiles.append({'source_tile':path.name,'geometry':land})
  records.append({'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size,'raw_record_count':len(g),'land_area_square_degrees':land.area,'integer_edge_vertices_changed':int(np.any(delta>0,axis=1).sum()),'maximum_coordinate_change_degrees':float(delta.max(initial=0))})
 tileg=gpd.GeoDataFrame(tiles,crs=4326);tileg.to_parquet(out/'organized-source-tile-land.parquet',index=False)
 rows=[];components=[];selection=[]
 for name,code,bounds in [('Lakshadweep','U06',(71,8,74,13)),('Andaman and Nicobar Islands','U01',(91.5,6,94.5,13.8))]:
  region=box(*bounds)
  subset=tileg[tileg.geometry.intersects(region)]
  merged=subset.geometry.union_all();assert merged.is_valid
  selected=[]
  for i,p in enumerate(shapely.get_parts(merged)):
   if p.is_empty or p.geom_type!='Polygon':continue
   use=region.covers(p.representative_point())
   selection.append({'state_code':code,'component_index':i,'included':use,'bounds':list(p.bounds),'selection_point':[p.representative_point().x,p.representative_point().y]})
   if use:
    assert region.covers(p),(code,'selection box truncates a whole component',p.bounds)
    selected.append(p)
    components.append({'state_code':code,'source_component':i,'geometry':p})
  geom=shapely.union_all(selected);assert geom.is_valid
  rows.append({'state_code':code,'pc_no':1,'pc_name':name,'source_reference':'SRTM Water Body Data; historical source footprint','geometry_method':'organized source rings; ocean complement; numerical tile-edge normalization','historical_shoreline_certified':False,'geometry':geom})
 result=gpd.GeoDataFrame(rows,crs=4326)
 result.to_parquet(out/'historical-pc-swbd-source-reference.parquet',index=False)
 result.to_file(out/'historical-pc-swbd-source-reference.geojson',driver='GeoJSON')
 parts=gpd.GeoDataFrame(components,crs=4326);parts['area_km2']=parts.to_crs(6933).area/1e6;parts.to_parquet(out/'source-land-components.parquet',index=False)
 areas=result.to_crs(6933).area/1e6
 report={'source_files':records,'record_ring_audits':audits,'selection':selection,'selection_rule':'Retain complete land components within stated whole-territory bounding boxes; U01 includes Narcondam to94.5E and excludes Coco Islands north of13.8N. No coastline is clipped.','ring_coordinates_exactly_preserved_before_seam_normalization':True,'independent_binary_ring_parity_verified':True,'integer_edge_tolerance_degrees':1e-10,'changed_integer_edge_coordinate_occurrences':changed,'maximum_coordinate_change_degrees':coordinate_shift,'maximum_change_bound_m':coordinate_shift*111320,'areas_km2':dict(zip(result.state_code,areas)),'component_counts':parts.groupby('state_code').size().to_dict(),'geometry_valid':result.is_valid.tolist(),'notes':['Raw water records must be valid before any union. Default winding-only decoding wrongly filled nested island rings; organizing their existing topology restores them.','SWBD derives from SRTM imagery and landcover water masks under2003product guidance. Mission date alone is not proof of exact coastline vintage.','Land-footprint coverage must be checked against named-island inventory; missing minor islands/reefs remain explicit.','No GSHHS or DEM-derived coastline is included.']}
 (out/'source-topology-and-selection-verification.json').write_text(json.dumps(report,indent=2),encoding='utf8')
 print(json.dumps({k:report[k] for k in ['areas_km2','component_counts','geometry_valid','changed_integer_edge_coordinate_occurrences','maximum_coordinate_change_degrees','maximum_change_bound_m']},indent=2))

if __name__=='__main__':main()
