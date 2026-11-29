"""Replace only the defective SWBD Barren component with a dated SRTM grid footprint.

This is a fixed source-reference research footprint, not a certified historical
shoreline. SRTMGL3S V003 can contain later void fills. Its source-number layer has
not been checked here, so February 2000 is not asserted for every Barren cell.
"""
from pathlib import Path
import argparse, hashlib, json, zipfile
import geopandas as gpd
import numpy as np
import rasterio.features
from rasterio.transform import from_origin
import shapely
from shapely.geometry import Polygon, box, shape


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    here = Path(__file__).resolve().parent
    p = argparse.ArgumentParser()
    p.add_argument('--swbd-parts', type=Path, default=here/'verified-swbd/source-land-components.parquet')
    p.add_argument('--srtm', type=Path, default=here/'N12E093-fasma.SRTMGL3S.hgt.zip')
    p.add_argument('--output-dir', type=Path, default=here/'candidate-srtm-reference')
    args = p.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.srtm) as z:
        files = [n for n in z.namelist() if n.lower().endswith('.hgt')]
        assert len(files) == 1
        raw = z.read(files[0])
    a = np.frombuffer(raw, dtype='>i2').reshape(1201, 1201)
    assert a.size == 1201**2
    # HGT samples are posts. Each post contributes its half-spacing cell.
    transform = from_origin(93-1/2400, 13+1/2400, 1/1200, 1/1200)
    aoi = box(93.8, 12.2, 93.9, 12.35)
    sensitivity = []
    main_exterior = None
    for connectivity in [4, 8]:
        for level in [0, 1, 2, 5, 10, 15]:
            mask = a > level
            positive = [shape(g) for g, value in rasterio.features.shapes(
                mask.astype('uint8'), mask=mask, transform=transform,
                connectivity=connectivity) if value == 1]
            nearby = [g for g in positive if g.intersects(aoi)]
            largest = max(nearby, key=lambda g: g.area)
            exterior = Polygon(largest.exterior)
            assert exterior.is_valid and aoi.covers(exterior)
            metric = gpd.GeoSeries([largest, exterior], crs=4326).to_crs(32646)
            row = {'connectivity': connectivity, 'threshold_gt_m': level,
                   'selected_aoi_component_count': len(nearby),
                   'largest_positive_area_km2': metric.iloc[0].area/1e6,
                   'exterior_area_km2': metric.iloc[1].area/1e6,
                   'enclosed_nonpositive_area_km2': (metric.iloc[1].area-metric.iloc[0].area)/1e6}
            sensitivity.append(row)
            if connectivity == 4 and level == 0:
                main_exterior = exterior
                diagnostic = gpd.GeoDataFrame({'component_index': range(len(nearby)),
                    'selected': [g.equals(largest) for g in nearby], 'geometry': nearby}, crs=4326)
                diagnostic.to_parquet(args.output_dir/'barren-positive-components.parquet', index=False)
            if connectivity == 8 and level == 0:
                assert main_exterior.equals(exterior), 'Connectivity changes selected exterior'
    parts = gpd.read_parquet(args.swbd_parts)
    bad = parts[(parts.state_code == 'U01') & parts.geometry.intersects(aoi)]
    assert len(bad) == 1
    assert aoi.covers(bad.iloc[0].geometry)
    # Select by geography, not a GEOS-dependent component ordering.
    bad_area_km2 = bad.to_crs(6933).area.iloc[0]/1e6
    assert abs(bad_area_km2-41.103903927) < .001
    kept = parts.drop(index=bad.index).copy()
    rows = []
    for code, name in [('U06', 'Lakshadweep'), ('U01', 'Andaman and Nicobar Islands')]:
        geoms = list(kept[kept.state_code == code].geometry)
        if code == 'U01': geoms.append(main_exterior)
        geom = shapely.union_all(geoms)
        assert geom.is_valid
        rows.append({'state_code': code, 'pc_no': 1, 'pc_name': name,
            'boundary_version': 'historical-pc-islands-srtm-reference',
            'source_reference': 'SWBD; SRTMGL3S V003 Barren exterior' if code == 'U01' else 'SWBD',
            'geometry_method': 'Organized source rings and ocean complement; Barren-only SRTM grid exterior' if code == 'U01' else 'Organized source rings and ocean complement',
            'geometry_repaired': code == 'U01',
            'historical_shoreline_certified': False,
            'all_islets_complete': False,
            'source_date_note': 'SWBD targets February 2000 with ancillary source exceptions; Barren V003 fill vintage unresolved' if code == 'U01' else 'SWBD targets February 2000 with ancillary source exceptions',
            'geometry': geom})
    candidate = gpd.GeoDataFrame(rows, crs=4326)
    candidate.to_parquet(args.output_dir/'historical-pc-islands-srtm-reference.parquet', index=False)
    candidate.to_file(args.output_dir/'historical-pc-islands-srtm-reference.geojson', driver='GeoJSON')
    bad.to_parquet(args.output_dir/'rejected-barren-swbd-component.parquet', index=False)
    gpd.GeoDataFrame({'source':['SRTMGL3S V003'], 'geometry':[main_exterior]}, crs=4326).to_parquet(
        args.output_dir/'barren-grid-exterior.parquet', index=False)
    for row in rows:
        baseline = parts[parts.state_code == row['state_code']].geometry.union_all()
        expected = baseline if row['state_code'] == 'U06' else baseline.difference(bad.iloc[0].geometry).union(main_exterior)
        assert row['geometry'].equals(expected), 'Unexpected change outside Barren'
    metric = candidate.to_crs(6933)
    report = {'inputs': [{'file': args.swbd_parts.name, 'sha256': digest(args.swbd_parts)},
                        {'file': args.srtm.name, 'sha256': digest(args.srtm)}],
        'source_hgt_member': files[0], 'source_hgt_sha256': hashlib.sha256(raw).hexdigest(),
        'selection': 'Whole largest connected positive-elevation component within Barren AOI; retain its exterior including enclosed nonpositive interior cells. No coastline fitting, smoothing or boundary tracing.',
        'aoi': list(aoi.bounds), 'post_spacing_degrees': 1/1200,
        'rejected_source_component_index': int(bad.iloc[0].source_component),
        'rejected_source_component_area_km2': bad_area_km2,
        'source_void_cell_count': int((a == -32768).sum()),
        'source_zero_cell_count': int((a == 0).sum()),
        'source_negative_nonvoid_cell_count': int(((a < 0) & (a != -32768)).sum()),
        'source_positive_cell_count': int((a > 0).sum()),
        'connectivity_4_and_8_exteriors_equal': True,
        'sensitivity': sensitivity,
        'unchanged_outside_original_barren_component': True,
        'areas_km2': dict(zip(candidate.state_code, metric.area/1e6)),
        'component_counts': {r['state_code']: len(shapely.get_parts(r['geometry'])) for r in rows},
        'candidate_parquet_sha256': digest(args.output_dir/'historical-pc-islands-srtm-reference.parquet'),
        'candidate_geometry_wkb_sha256': {r['state_code']: hashlib.sha256(r['geometry'].wkb).hexdigest() for r in rows},
        'limitations': ['Not a certified historical shoreline or complete all-islet inventory.',
            'Barren source is V003, produced in 2012. Cell-specific original SRTM versus later fill provenance remains unresolved.',
            'Enclosed nonpositive elevations are not proof of sea or excluded constituency territory.',
            'Disconnected positive-elevation sea artifacts were excluded by the largest-component rule; threshold sensitivity is recorded.',
            'Modern reference coordinates are used for verification only and are not copied or fitted into the output.']}
    (args.output_dir/'build-verification.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    print(json.dumps({k: report[k] for k in ['areas_km2','component_counts','candidate_parquet_sha256']}, indent=2))


if __name__ == '__main__': main()
