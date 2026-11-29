"""Build an approximate 2001 state edition from existing, attributed GIS inputs.

This does not georeference the FLAME snapshots or assign exact-day validity.
"""
import argparse
import hashlib
import json
from pathlib import Path

import geopandas as gpd
from shapely.geometry import MultiPolygon


NAMES = [
    'Jammu and Kashmir', 'Himachal Pradesh', 'Punjab', 'Chandigarh',
    'Uttaranchal', 'Haryana', 'Delhi', 'Rajasthan', 'Uttar Pradesh',
    'Bihar', 'Sikkim', 'Arunachal Pradesh', 'Nagaland', 'Manipur',
    'Mizoram', 'Tripura', 'Meghalaya', 'Assam', 'West Bengal', 'Jharkhand',
    'Orissa', 'Chhattisgarh', 'Madhya Pradesh', 'Gujarat', 'Daman and Diu',
    'Dadra and Nagar Haveli', 'Maharashtra', 'Andhra Pradesh', 'Karnataka',
    'Goa', 'Lakshadweep', 'Kerala', 'Tamil Nadu', 'Pondicherry',
    'Andaman and Nicobar Islands',
]
UT_CODES = {'04', '07', '25', '26', '31', '34', '35'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n',
                    encoding='utf-8', newline='\n')


def build(args):
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    source = gpd.read_file(args.districts).to_crs('EPSG:4326')
    islands = gpd.read_parquet(args.islands).to_crs('EPSG:4326')
    if sha(args.islands) != '4ed6c5af48ffc237e85e418fb67c4ce137ed1eb66a384569f15d77068c00ce0f':
        raise ValueError('Island source differs from the verified published edition')
    assert len(source) == 594 and source.is_valid.all()
    assert set(source.ST_CEN_CD) == {f'{i:02}' for i in range(1, 36)} | {'99'}
    # The additional code 99 feature is the source's claimed external territory,
    # not an additional census district or state. Retain its source treatment.
    source['state_code'] = source.ST_CEN_CD.replace({'99': '01'})
    rows = []
    for number, name in enumerate(NAMES, 1):
        code = f'{number:02}'
        parts = source[source.state_code == code]
        geometry = parts.geometry.union_all()
        attribution = 'DataMeet district polygons, Census 2001 edition'
        license_id = 'CC-BY-2.5-IN'
        geometry_period = 'Census 2001 edition; compiled 2014; exact survey dates unknown'
        limits = 'Generalized research geometry; exact-day line validity not established'
        if code in {'31', '35'}:
            island_code = {'31': 'U06', '35': 'U01'}[code]
            geometry = islands.loc[islands.state_code == island_code, 'geometry'].item()
            attribution = 'USGS/NASA SWBD and SRTMGL3S; existing verified island reference'
            license_id = 'US-Public-Domain'
            geometry_period = 'SWBD February 2000 target; ancillary exceptions; Barren V003 fill dates unresolved'
            limits = 'Land only; minor islets omitted; not a complete shoreline or marine boundary'
        if code == '01':
            limits += '; source-claimed extent retained, not a map of de facto control'
        if geometry.geom_type == 'Polygon':
            geometry = MultiPolygon([geometry])
        rows.append(dict(state_code=code, state_name=name,
                         unit_type='union_territory' if code in UT_CODES else 'state',
                         framework_year=2001, precision='approximated',
                         valid_from=None, valid_to=None,
                         source_rows=len(parts), source_codes=','.join(sorted(set(parts.ST_CEN_CD))),
                         geometry_period=geometry_period, source=attribution,
                         license=license_id, limitations=limits, geometry=geometry))
    result = gpd.GeoDataFrame(rows, crs='EPSG:4326')
    assert len(result) == 35 and result.is_valid.all() and not result.is_empty.any()
    result.to_parquet(output / 'india-states-2001-approximated.parquet', index=False)
    # Explicit LF bytes make checksums identical on Windows and Unix.
    (output / 'india-states-2001-approximated.geojson').write_text(
        result.to_json(drop_id=True, na='null') + '\n', encoding='utf-8', newline='\n')
    result.to_file(output / 'india-states-2001-approximated.gpkg', layer='states_2001', driver='GPKG')
    provenance = {
        'schema_version': 1, 'edition': '2001 state framework, approximated',
        'framework_year': 2001, 'valid_from': None, 'valid_to': None,
        'state_count': 28, 'union_territory_count': 7,
        'geometry_method': 'Dissolve existing DataMeet Census 2001 district polygons by state code; retain source code 99 within Jammu and Kashmir; reuse the two existing SRTM island footprints. No fitted coordinates or newly drawn boundaries.',
        'source_files': [{'filename': p.name, 'sha256': sha(p)} for p in sorted(args.districts.parent.glob('2001_Dist.*'))],
        'district_source': 'https://github.com/datameet/maps/tree/master/Districts/Census_2001',
        'district_terms': 'https://github.com/datameet/maps/blob/master/Districts/README.md',
        'district_license': 'CC-BY-2.5-IN',
        'island_source': 'https://github.com/yashveeeeeeer/india-geodata/releases/download/historical-pc-islands-srtm-2026-11/historical-pc-islands-srtm-reference.parquet',
        'island_sha256': sha(args.islands),
        'island_review': 'https://github.com/yashveeeeeeer/india-geodata/blob/main/data/electoral/historical-review/final-14-review/islands-README.md',
        'source_snapshot_relation': 'Alternative to the displaced 2001 historical snapshot, not a correction or endorsement of the original district polygons. Original archives remain unchanged.',
        'limits': [
            'State framework and names are 2001; exact-day validity remains unknown.',
            'This is approximate research geometry, not a certified historical survey.',
            'The 594 source rows include an extra claimed-territory feature. They are not 594 Census districts.',
            'District identifiers and boundaries are not validated or published as corrected districts here.',
            'Island footprints reuse their published omissions, uncertain shorelines and source-date limitations.',
            'Small inherited gaps and overlaps are measured, not silently trimmed.',
        ],
    }
    write_json(output / 'provenance.json', provenance)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--districts', type=Path, required=True)
    parser.add_argument('--islands', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    options = parser.parse_args()
    frame = build(options)
    print(f'Built {len(frame)} state/UT features in three GIS formats')
