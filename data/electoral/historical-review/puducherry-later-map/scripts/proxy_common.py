"""Rebuild and inspect the separate later-map Puducherry research proxy."""
from pathlib import Path
import hashlib
import json
import geopandas as gpd
import numpy as np
from pyproj import Transformer
from shapely.geometry import Point, Polygon, box
from shapely.ops import transform, unary_union

EDITION_ID = 'puducherry-pc-later-map-proxy'
LABEL = 'Puducherry -- later-map research proxy (1 PC)'
TO_UTM = Transformer.from_crs(4326, 32644, always_xy=True).transform
TO_GEO = Transformer.from_crs(32644, 4326, always_xy=True).transform


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def geometry_digest(geometry):
    return hashlib.sha256(geometry.wkb).hexdigest()


def check_inputs(evidence):
    evidence = Path(evidence).resolve()
    manifest = read(evidence / 'manifest.json')
    for relative, expected in manifest['file_sha256'].items():
        path = (evidence / relative).resolve()
        assert path.is_relative_to(evidence), relative
        assert digest(path) == expected, 'Changed evidence: ' + relative
    return manifest


def original_geometry(evidence):
    frame = gpd.read_parquet(Path(evidence) / 'inputs/datameet-pc2019-pondicherry.parquet')
    assert len(frame) == 1 and frame.crs.to_epsg() == 4326
    return frame.geometry.iloc[0]


def paper_coordinates(points, registration):
    inverse = np.asarray(registration['inverse'])
    ground = (np.c_[np.asarray(points), np.ones(len(points))] @ inverse.T)[:, :2]
    lon, lat = TO_GEO(ground[:, 0], ground[:, 1])
    return np.c_[lon, lat].tolist()


def rebuild(evidence):
    evidence = Path(evidence)
    check_inputs(evidence)
    source = original_geometry(evidence)
    fits = {r['file']: r for r in read(evidence / 'controls/yanam-2023-registration.json')}
    points = read(evidence / 'interpretation/refined-pdf-vertices.json')
    west = paper_coordinates(points['west'], fits['yanam-czmp-2023-1.pdf'])
    east = paper_coordinates(points['east'], fits['yanam-czmp-2023-py09.pdf'])
    coast = west + east
    mask = Polygon([(80, 18), (84, 18), (84, coast[-1][1])] + coast[::-1] + [(80, coast[0][1])])
    assert mask.is_valid
    yanam = source.intersection(box(82, 16.5, 82.5, 17))
    main = yanam.intersection(mask)
    islands = [Polygon(paper_coordinates(points[key], fits[file])) for key, file in [
        ('francetippa', 'yanam-czmp-2023-1.pdf'),
        ('iskitippah', 'yanam-czmp-2023-py09.pdf'),
    ]]
    assert all(g.is_valid for g in [main, *islands])
    new_yanam = unary_union([main, *islands])
    small = gpd.read_parquet(evidence / 'inputs/soi-small-enclave.parquet').geometry.iloc[0]
    others = [g for g in source.geoms if g.centroid.x < 82]
    result = unary_union([*others, small, new_yanam])
    assert result.is_valid and result.geom_type == 'MultiPolygon'
    manifest = read(evidence / 'manifest.json')
    assert geometry_digest(result) == manifest['reviewed_geometry_wkb_sha256'], 'Geometry differs from reviewed candidate'
    return result


def candidate_frame(evidence):
    geometry = rebuild(evidence)
    identity = read(Path(evidence) / 'identity.json')
    assert identity['state_code'] == 'U07' and identity['pc'] == 1
    return gpd.GeoDataFrame([{
        'state_code': identity['state_code'], 'pc': identity['pc'],
        'pc_name': identity['pc_name'], 'state': 'Puducherry',
        'boundary_edition': EDITION_ID, 'edition_label': LABEL,
        'identity_reference_year': 2004,
        'geometry_vintage': 'DataMeet 2019; SOI undated; Yanam district outlines mapped 2017-18 and published as drafts in 2023',
        'geography_scope': 'Later-map physical research proxy; exact historical jurisdiction and shoreline not established',
        'historical_yanam_gap': 'Census 2001: 17 sq km counted; 13 sq km disputed and counted in neither state',
        'exact_historical_geography': False,
        'reuse_terms': 'Source-specific terms; DataMeet CC BY-SA 2.5 India; see SOURCE_TERMS.md',
        'geometry': geometry,
    }], crs=4326)


def point_check(geometry, record):
    lon, lat = record['lon'], record['lat']
    project = Transformer.from_crs(4326, 32643 if lon < 77 else 32644, always_xy=True).transform
    point = Point(lon, lat)
    return {**record, 'candidate_contains': bool(geometry.covers(point)),
            'distance_to_boundary_m': float(transform(project, geometry.boundary).distance(transform(project, point)))}


def refit_check(registration, paper_key, ground_key):
    paper = np.asarray(registration[paper_key])
    ground = np.asarray(registration[ground_key])
    matrix = np.linalg.lstsq(np.c_[ground, np.ones(len(ground))], paper, rcond=None)[0]
    inverse = np.linalg.inv(np.vstack([matrix.T, [0, 0, 1]]))
    mapped = (np.c_[paper, np.ones(len(paper))] @ inverse.T)[:, :2]
    errors = np.linalg.norm(mapped - ground, axis=1)
    # Four corners fit, remaining grid intersections held out. This measures
    # printed-grid consistency, not external geographic or boundary accuracy.
    train = [0, 2, 6, 8]
    holdout = [i for i in range(len(paper)) if i not in train]
    fit = np.linalg.lstsq(np.c_[ground[train], np.ones(4)], paper[train], rcond=None)[0]
    inv = np.linalg.inv(np.vstack([fit.T, [0, 0, 1]]))
    pred = (np.c_[paper[holdout], np.ones(len(holdout))] @ inv.T)[:, :2]
    return {'all_grid_fit_max_m': float(errors.max()),
            'held_out_grid_max_m': float(np.linalg.norm(pred - ground[holdout], axis=1).max()),
            'interpretation': 'Numerical graticule registration only; no boundary accuracy claim'}
