"""Package verified GIS outputs and update their download catalog records."""
import argparse
import hashlib
import importlib.util
import json
import shutil
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://github.com/yashveeeeeeer/india-geodata'
TAG = 'electoral-gis-2026-11-29-v7'


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def component_terms(metadata, slug):
    original=metadata.get('source_license',metadata['license'])
    metadata['source_license']=original
    metadata['source_terms_summary']=metadata.get('source_terms_summary',metadata['terms_summary'])
    for file in metadata['files']:
        if file.get('download_kind')!='GIS data':
            file['terms_url']=original['url']
    if slug!='sage':
        metadata['license']={'id':'Varies by component','name':'Result source and boundary component terms',
            'url':f'{BASE}/blob/main/data/electoral/results/{slug}/GIS.md'}
        metadata['terms_summary']=metadata['source_terms_summary']+' Joined boundaries retain their own attribution, share-alike and research/non-commercial terms, as applicable. See GIS.md for component credits and licences.'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir',type=Path,default=ROOT/'.cache/electoral-gis')
    parser.add_argument('--source-dir',type=Path,default=ROOT/'.cache/electoral-results')
    parser.add_argument('--output',type=Path,default=ROOT/'.cache/electoral-gis-release')
    parser.add_argument('--collections',nargs='+',default=['in-rolls','eci','tcpd','sage','bhavnani'])
    parser.add_argument('--tag',default=TAG)
    parser.add_argument('--checked-on',default=date.today().isoformat())
    args=parser.parse_args()
    checked=date.fromisoformat(args.checked_on)
    args.output.mkdir(parents=True,exist_ok=True)
    editions={e['id']:e for e in json.loads((ROOT/'docs/_data/electoral_editions.json').read_text(encoding='utf-8'))['editions']}
    boundary_map={'ac-2014':'susewind-ac','ac-pre2008':'pre2008-ac',
        'pc-2019':'datameet-pc','pc-2024':'india-pc-2024','ac-jk2022':'jk-ac-2022',
        'ac-sikkim2024':'sikkim-ac-2024','ac-datameet':'datameet-ac','pc-wb2014':'susewind-pc'}
    boundary_map['pc-pre2008']='pre2008-pc-reconstructed'
    boundary_map.update({'pc-pre2000':'pre2000-pc-reconstructed','pc-post2000':'post2000-pc-reconstructed'})
    boundary_map.update({'ac-assam2023':'eci-2026-assam','ac-wb2016':'eci-2026-west_bengal'})
    credits={'in-rolls':'ECI, in-rolls and TCPD','eci':'Election Commission of India',
        'tcpd':'TCPD, Ashoka University','bhavnani':'Rikhil R. Bhavnani','sage':'Noah Dasanaike / SAGE'}
    summaries={
        'in-rolls':'Recent election winners and parties joined to constituency boundaries, with original candidate results and by-election files.',
        'eci':'Lok Sabha 2024 winning candidates and parties joined to constituency boundaries, with the archived ECI results table.',
        'tcpd':'Election results in CSV, verified constituency boundaries in GIS, and the original TCPD candidate archive.',
        'bhavnani':'Election results in CSV, verified constituency boundaries in GIS, and Bhavnani’s original Stata files.',
        'sage':'Lok Sabha 2019 candidate votes in CSV, with polling-station locations available as GIS points.'}
    combined={}
    for slug in args.collections:
        directory=ROOT/'data/electoral/results'/slug
        folder=args.input_dir/slug
        metadata=json.loads((directory/'metadata.json').read_text(encoding='utf-8'))
        extra_tables=[f for f in metadata['files'] if f.get('table_role')=='candidate_votes_csv']
        originals=[f for f in metadata['files'] if f.get('download_kind')!='GIS data' and f.get('table_role') not in {'complete_contests','candidate_votes_csv'}]
        for file in originals:
            assert sha(args.source_dir/slug/file['filename'])==file['sha256'],file['filename']
            file['download_kind']='Derived tables' if file.get('derived') else 'Original data'
        report=json.loads((folder/'audit.json').read_text(encoding='utf-8'))
        assert report['invalid_output_geometries']==0
        is_sage=slug=='sage'
        count=report['mapped_stations' if is_sage else 'mapped_winners']
        total=report['total_stations' if is_sage else 'total_contests']
        csvfiles=[]
        if slug in {'tcpd','bhavnani'}:
            spec=importlib.util.spec_from_file_location('electoral_csv',ROOT/'scripts/build-electoral-csv.py')
            table_builder=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(table_builder)
            csv_report=table_builder.build(slug,args.input_dir,args.source_dir)
            shutil.copyfile(folder/'csv-audit.json',directory/'csv-audit.json')
            csv_name=f'{slug}-election-results.csv'
            shutil.copyfile(folder/'results.csv',args.output/csv_name)
            csvfiles.append(dict(id=f'{slug}-csv',filename=csv_name,label='All election contests -- CSV',
                description='One row per constituency election, including results without a verified boundary. Winner fields remain blank where the source outcome is unresolved.',
                coverage_note=f'{total:,} contests retained. GIS availability is recorded for each row.',
                download_kind='CSV results',table_role='complete_contests',derived=True,
                election_type='Lok Sabha & Vidhan Sabha',edition=f"{int(csv_report['earliest_year'])}-{int(csv_report['latest_year'])}",
                region='India',format='csv',coordinate_system=None,row_count=total,row_unit='constituency-election contest',
                columns=table_builder.FIELDS,
                size_bytes=csv_report['csv']['bytes'],size=f"{csv_report['csv']['bytes']/1048576:.1f} MB",sha256=csv_report['csv']['sha256'],
                storage='release',release_tag=args.tag,download_url=f'{BASE}/releases/download/{args.tag}/{csv_name}',
                source_url=f'{BASE}/blob/main/data/electoral/results/{slug}/csv-audit.json',
                terms_url=f'{BASE}/blob/main/data/electoral/results/{slug}/GIS.md',checked_on=args.checked_on))
        if is_sage:
            used=[]
            description='GeoPackage and GeoParquet points, plus all candidate votes linked by station_id. Coordinates use WGS 84 (EPSG:4326).'
            note=f'{count:,} of {total:,} stations have locations. Vote-quality flags are included; leading candidates are not constituency winners.'
            usage='Open polling-stations.gpkg in QGIS or another GIS. Join candidate-votes.parquet using station_id for individual candidates. The GeoParquet points contain the same location and leading-candidate attributes. unlocated-stations.csv retains stations without accepted coordinates.\n\nLeading candidates exclude NOTA and are blank for ties, missing or negative votes, and zero-vote contests. vote_total_matches flags discrepancies between summed votes and the source total. These flags describe the source, without correcting its vote values. Points are source geocodes, not official polling-station surveys.'
        else:
            import pyarrow.parquet as pq
            used=sorted(set(pq.read_table(folder/'winners.parquet',columns=['boundary_edition']).column(0).to_pylist()) |
                (set(pq.read_table(folder/'unresolved-results.parquet',columns=['boundary_edition']).column(0).to_pylist())
                 if (folder/'unresolved-results.parquet').exists() else set()))
            description='Winning candidates, parties and votes attached to constituency polygons. Includes GeoPackage and GeoParquet files in WGS 84 (EPSG:4326).'
            note=("542 reported constituencies mapped. Surat's uncontested result is absent from this source." if slug=='eci' else
                f'{count:,} of {total:,} contests mapped. Unmatched contests and their reasons are included.')+' Community boundaries are approximate.'
            nonterritorial=report.get('nonterritorial_contests',0)
            if nonterritorial:
                territorial=report['territorial_contests']
                sangha=f'{nonterritorial} non-territorial Sangha result'+('s' if nonterritorial!=1 else '')+' included separately.'
                note=f'{count:,} of {territorial:,} territorial contests mapped. {sangha} Community boundaries are approximate.'
            usage='Open election-results.gpkg and choose the winners layer. It is a registered spatial view joining results to boundaries by boundary_id, tested with GDAL. winners.parquet provides the same joined features as a GeoParquet file. Filter by level (AC or PC), year, state and source_file before mapping one election.\n\nThe boundaries layer stores each geometry once. The results table retains source_file and source_row (one-based data row, excluding a CSV header) for traceability. Boundary IDs are edition-specific, not stable constituency identifiers across delimitation. unmatched.csv retains every contest excluded from winners and its reason. Where its boundary is verified, an unresolved contest also appears in unresolved-results.parquet and the unresolved_results GeoPackage layer, with candidate, party and votes blank. Bhavnani decimal election years are preserved, including 2005.1.\n\nWinners exclude NOTA. Ambiguous votes or ranks remain unresolved. Source-declared or individually verified uncontested outcomes have result_status=unopposed; their original missing or zero vote values are preserved. A targeted correction for the duplicate date-string candidate in Andipatti 2019 retains the genuine candidate row, with result_status=verified_source_correction. Missing outcomes are not invented. Cross-archive name evidence is in verified-joins.csv; both original and boundary names are retained. These are research maps, not certified legal or survey boundaries.'
            if nonterritorial:
                usage=usage.replace('unmatched.csv retains every contest excluded from winners and its reason.',
                    'unmatched.csv retains unresolved territorial contests and their reasons.')
                usage+='\n\nSangha has no geographical boundary, as confirmed by the Chief Electoral Officer, Sikkim. Its results are retained in the nonterritorial_results GeoPackage attribute table and nonterritorial-results.csv, with geometry_status=not_applicable_nonterritorial and no boundary_id. They are counted separately from missing boundaries. See SANGHA.md and sangha-provenance.json for the official evidence. No state polygon, monastery footprint or point is substituted for this electorate.'
                for name in ['SANGHA.md','sangha-provenance.json']:
                    shutil.copyfile(ROOT/'data/electoral/results'/name,folder/name)
            reviews=ROOT/'data/electoral/results/verified-joins.csv'
            if reviews.exists():
                import pandas as pd
                evidence=pd.read_csv(reviews,keep_default_na=False)
                original_names={f['filename'] for f in originals}
                evidence[evidence.source_file.isin(original_names)].to_csv(folder/'verified-joins.csv',index=False)
        boundary_credits=[]
        for key in used:
            e=editions[boundary_map[key]]
            boundary_credits.append(dict(edition=key,source=e['source_url'],license=e['license'],license_url=e.get('license_url',e['source_url'])))
        credits_text='\n'.join(f"- {x['edition']}: {x['source']}\n  Terms: {x['license']} ({x['license_url']})." for x in boundary_credits)
        validation_sources=[]
        if slug in {'tcpd','bhavnani'}:
            peer='bhavnani' if slug=='tcpd' else 'tcpd'
            other=json.loads((ROOT/'data/electoral/results'/peer/'metadata.json').read_text(encoding='utf-8'))
            validation_sources.append(dict(collection=peer,citation=other['citation'],
                license=other.get('source_license',other['license']),
                terms_summary=other.get('source_terms_summary',other['terms_summary'])))
            credits_text+='\n- Cross-archive verification: '+other['citation']+'\n  Terms: '+validation_sources[0]['terms_summary']
        if 'ac-pre2008' in used:
            credits_text+='\n- Historical assembly geometry: credit Sandip Sukhtankar and Manasa Patnam; research reuse only.'
        if 'pc-pre2008' in used:
            credits_text+='\n- Historical parliamentary geometry: reconstructed from Sandip Sukhtankar and Manasa Patnam assembly polygons using ECI\'s 1976 constituency composition. Research reuse with attribution; the author requests sharing improvements. The reconstruction covers 338 seats in 16 states and retains the approximate source geometry. See historical-pc-provenance.json and historical-pc-composition.csv in this download.'
            for name in ['historical-pc-composition.csv','historical-pc-provenance.json',
                         'historical-pc-membership.csv','historical-pc-audit.json']:
                shutil.copyfile(ROOT/'data/electoral/results'/name,folder/name)
        if any(x in used for x in ['pc-pre2000','pc-post2000']):
            credits_text+='\n- Additional historical parliamentary geometry: Sandip Sukhtankar and Manasa Patnam assembly polygons, reconstructed with ECI 1976 membership and the Bihar, Madhya Pradesh and Uttar Pradesh Reorganisation Acts, 2000. Separate editions contain 174 seats for 1977-1999 and 174 for 2001-2008. Research use with attribution; share improvements. Composition, crosswalks, official spelling evidence and limitations are included in HISTORICAL_REORGANISATION.md and its companion files.'
            for name in ['HISTORICAL_REORGANISATION.md','historical-reorganisation-provenance.json',
                         'historical-reorganisation-pc-composition.csv','historical-reorganisation-ac-crosswalk.csv',
                         'historical-reorganisation-audit.json','historical-ac-name-evidence.csv']:
                shutil.copyfile(ROOT/'data/electoral/results'/name,folder/name)
        if 'ac-2014' in used:
            credits_text+='\n- 2014 assembly geometry: Raphael Susewind (2014), GIS shapefiles for India’s parliamentary and assembly constituencies, DOI 10.4119/unibi/2674065. Converted by ramSeraph / indian_admin_boundaries; invalid polygons repaired in this derivative.'
        if 'ac-datameet' in used:
            credits_text+='\n- Additional assembly geometry: DataMeet Trust, CC BY 2.5 India. Reviewed missing seats only; matching multipart features are dissolved.'
        if any(x in used for x in ['ac-assam2023','ac-wb2016']):
            credits_text+='\n- Recent Assam and West Bengal assembly references: Election Commission of India results maps, attributed and converted by saisantoshv3 / assemnbly_gis_files. The mirror does not specify a data licence; no CC or public-domain licence is asserted. Source links, immutable file hashes, official constituency evidence and limits of verification are in recent-ac-provenance.json. Assam uses the 2023 framework for 2026 results; the five November 2024 by-elections retain older geometry. West Bengal uses the 2026 map reference for the six affected post-2016 seats only. Invalid source polygons are repaired in these derivatives.'
            for name in ['recent-ac-provenance.json','recent-ac-audit.json','assam-2023-roster.csv']:
                shutil.copyfile(ROOT/'data/electoral/results'/name,folder/name)
        if 'pc-wb2014' in used:
            credits_text+='\n- Pre-enclave-transfer parliamentary geometry for West Bengal seats 1, 2 and 3: Raphael Susewind (2014), DOI 10.4119/unibi/2674065; CC BY-NC-SA 4.0.'
        if any(x in used for x in ['pc-2019','pc-2024']):
            credits_text+='\n- Parliamentary geometry: DataMeet Trust. The 2024 edition includes shijithpk / 2024_maps_supplement updates for Assam and Jammu & Kashmir.' if 'pc-2024' in used else '\n- Parliamentary geometry: DataMeet Trust.'
        if csvfiles:
            usage+='\n\nresults.csv contains every constituency-election contest in this archive, including mapped winners, unresolved outcomes, missing boundaries and non-territorial Sangha. It is also offered as a separate CSV download. geometry_status distinguishes verified_polygon, not_available and not_applicable_nonterritorial. A verified polygon does not imply a verified winner: check result_status and result_issue. boundary_id links available geometry to this package. Original candidate-level files remain available separately; the CSV is a derived contest summary. Historical source state labels and fractional election years are preserved. See csv-audit.json for the source accounting and CSV checks.'
            credits_text+='\n- Retained Dadra and Nagar Haveli parliamentary extent: ECI confirms the 2008 boundary framework continues after the UT merger in its 16 March 2024 election schedule, section 17(A): https://www.pib.gov.in/PressReleasePage.aspx?PRID=2015227 . The 2021 successor seat 2 links to the existing DataMeet predecessor seat 1 after name verification. Original result codes remain unchanged.'
        README=f"# {metadata['title']} -- GIS download\n\n{description}\n\n{note}\n\n## Use the data\n\n{usage}\n\n## Credits and reuse\n\n{metadata['citation']}\n\n{metadata['terms_summary']}\n\n{credits_text}\n\nResult attributes and boundary components retain their respective source terms. No blanket licence is asserted for this collection. The GeoPackage keeps the boundary and result tables separate; source restrictions on results do not remove rights granted for the boundary components.\n\n## Processing and validation\n\nState and seat codes must agree with reviewed constituency names and a compatible boundary edition. Matching does not use fuzzy names or point geocoding. Display-only regions and non-territorial Sangha are excluded from polygon joins. Invalid polygon inputs are repaired with make_valid and polygonal components retained. Original downloads are unchanged.\n\nSee audit.json for source hashes, counts and excluded records, and source-metadata.json for complete result citations and original download links. Build scripts and methodology: {BASE}/blob/main/data/electoral/results/GIS.md.\n"
        if is_sage:
            README=README.replace('State and seat codes must agree with reviewed constituency names and a compatible boundary edition. Matching does not use fuzzy names or point geocoding. Display-only regions and non-territorial Sangha are excluded from polygon joins. Invalid polygon inputs are repaired with make_valid and polygonal components retained.', 'All six source key fields (NAME1, NAME2, NAME3, NAME3_b, NAME3_c and year) match exactly, with nulls treated consistently. Every candidate row has a station_id. Source EPSG:3857 points are transformed to EPSG:4326 and checked against the source latitude and longitude. Missing locations are not inferred.')
        assert '\u2014' not in README
        (folder/'README.md').write_text(README,encoding='utf-8')
        source_meta={key:metadata[key] for key in ['name','title','citation','sources']}
        source_meta.update(files=originals,license=metadata.get('source_license',metadata['license']),
            terms_summary=metadata.get('source_terms_summary',metadata['terms_summary']))
        if validation_sources:
            source_meta['validation_sources']=validation_sources
        write_json(folder/'source-metadata.json',source_meta)
        report['boundary_sources']=boundary_credits
        report['original_files_verified']={f['filename']:f['sha256'] for f in originals}
        write_json(folder/'audit.json',report)
        write_json(directory/'gis-audit.json',report)
        # A zero-unmatched download still has a readable CSV header.
        if not is_sage and report['unmatched_contests']==0 and not (folder/'unmatched.csv').exists():
            (folder/'unmatched.csv').write_text('state,year,level,seat_no,constituency,join_status\n',encoding='utf-8')
        files=sorted(p for p in folder.iterdir() if p.is_file() and p.name!='SHA256SUMS')
        (folder/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in files),encoding='utf-8')
        files.append(folder/'SHA256SUMS')
        filename=f'{slug}-electoral-gis.zip'
        zipped=args.output/filename
        with zipfile.ZipFile(zipped,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
            for file in files:
                info=zipfile.ZipInfo(file.name,date_time=(checked.year,checked.month,checked.day,0,0,0))
                info.compress_type=zipfile.ZIP_DEFLATED
                with file.open('rb') as src,archive.open(info,'w',force_zip64=True) as dest:
                    shutil.copyfileobj(src,dest,1024*1024)
        with zipfile.ZipFile(zipped) as archive:
            assert archive.testzip() is None
        gisfile=dict(id=f'{slug}-gis',filename=filename,label='Polling-station points and votes' if is_sage else 'Constituency winners and boundaries',
            description=description,coverage_note=note,download_kind='GIS data',derived=True,
            election_type='Lok Sabha' if slug in {'eci','sage'} else 'Lok Sabha & Vidhan Sabha',
            edition={'sage':'2019','eci':'2024','in-rolls':'2016–2026','tcpd':'1977–2023','bhavnani':'1977–2015'}[slug],
            region='India',format='zip',coordinate_system='EPSG:4326',row_count=count,
            row_unit='located polling station' if is_sage else 'matched constituency election winner',
            size_bytes=zipped.stat().st_size,size=f'{zipped.stat().st_size/1048576:.1f} MB',sha256=sha(zipped),
            storage='release',release_tag=args.tag,download_url=f'{BASE}/releases/download/{args.tag}/{filename}',
            source_url=f'{BASE}/blob/main/data/electoral/results/{slug}/gis-audit.json',
            terms_url=f'{BASE}/blob/main/data/electoral/results/{slug}/GIS.md',checked_on=args.checked_on)
        metadata.update(files=[gisfile]+csvfiles+extra_tables+originals,description=summaries[slug],credit_short=credits[slug],checked_on=args.checked_on,
            geographic_status='Polling-station points with votes' if is_sage else 'Constituency polygons with winners',
            formats=list(dict.fromkeys(['zip']+(['csv'] if csvfiles else [])+metadata['formats'])),coordinate_system='EPSG:4326 for GIS package; source files vary',
            guide_label='Choose CSV or GIS' if extra_tables else 'Choose GIS data & download',gis={'file_id':gisfile['id'],'audit_url':gisfile['source_url'],
                'coverage_note':note,'boundary_sources':boundary_credits})
        if validation_sources:
            metadata['validation_sources']=validation_sources
        component_terms(metadata,slug)
        write_json(directory/'metadata.json',metadata)
        write_json(directory/'manifest.json',dict(checked_on=args.checked_on,release_tag=metadata['storage']['release_tag'],files=metadata['files']))
        (directory/'SHA256SUMS').write_text(''.join(f"{f['sha256']}  {f['filename']}\n" for f in metadata['files']),encoding='utf-8')
        (directory/'GIS.md').write_text(README,encoding='utf-8')
        readme=(directory/'README.md').read_text(encoding='utf-8')
        marker='\n## GIS download\n'
        if marker in readme:
            readme=readme.split(marker)[0]
        readme+=f'\n## GIS download\n\n[Download the GIS package]({gisfile["download_url"]}) ({gisfile["size"]}). {note}\n\nSee [GIS usage, processing and component credits](GIS.md) and the [audit](gis-audit.json).\n'
        if csvfiles:
            readme+=f'\n[Download all election contests as CSV]({csvfiles[0]["download_url"]}) ({csvfiles[0]["size"]}). Includes all {total:,} contests, with result and geometry statuses.\n'
        (directory/'README.md').write_text(readme,encoding='utf-8')
        combined[slug]=dict(filename=filename,sha256=gisfile['sha256'],size_bytes=gisfile['size_bytes'],mapped=count,total=total)
        if csvfiles:
            combined[slug+'-csv']={k:csvfiles[0][k] for k in ['filename','sha256','size_bytes','row_count']}
        print(slug,combined[slug],flush=True)
    write_json(args.output/'manifest.json',combined)
    (args.output/'SHA256SUMS').write_text(''.join(f"{f['sha256']}  {f['filename']}\n" for f in combined.values()),encoding='utf-8')


if __name__=='__main__':
    main()
