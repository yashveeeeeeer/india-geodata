"""Rebuild the reviewed Jammu fixed research footprint from two pinned sources.

Requires geopandas, shapely and pyarrow. Source archives remain unchanged.
The result is a coarse research footprint for the 2004 seat identity, not an
exact historical extent or a certified administered boundary.
"""
import argparse
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import shapely


DATAMEET_HASHES = {
    '.shp': 'b957908218b43eccf31bf6166bf2d01ed3a4576d6b218787334cb1756659ab51',
    '.dbf': '3c0fb374de0ddf04f2555dfadb97b195cc85b46f78dfd9b97849b6342b96cb41',
    '.prj': 'a02a27b1d1982c8516d83398e85a3c8b1aef1713c13ef4d84d7bde17430c07c4',
    '.shx': '51ee75d53a908eb78daa5acfe713e514ff465729448e5870b9d23c1dc036be25',
}
BLOCK_ARCHIVE_HASH = 'bea8f01ef78af90a926cea8c31e9a7f56068643704ed58ad2089f3346b932197'
SOURCE_GEOMETRY_HASHES = {
    'base': '17bbb8f0576ff1469c114cd7d7b9e571a796f6b0b4616430ce7ff36c3bf4c9ee',
    4348: '0e82af27a36b2ea3c449c1d26d4facda2d53efb05d8b48217f99f8981c13cfbb',
    7934: '7ea47cb5e35abc3feaaeda8bdf2357358f493789e0b53e80fbe9970a3b4d4be4',
}
CANDIDATE_WKB_HASH = 'ab42f4823f195bf15acaf81e9836a5fd13a202ad376eceee7f85db680600aeda'
CAUTIONS = (
    'Coarse fixed research footprint for the 2004 Jammu seat identity; not an exact 2004 extent '
    'or certified administered boundary. DataMeet geometry file revision 2019-04-02 and PMGSY '
    'block file revision 2022-02-23 are not survey dates. Old-district labels do not validate '
    '101.569 km2 of the addition intersecting unlabelled Bhuvan forest geometry. Rewar remains '
    'outside the retained internal edge by 0.342 km at the SOI label and 0.061 km at the '
    'separate habitation point. Nah, Mandhera and Kanah retain location or identity ambiguity; '
    'all four raw failures are preserved in the review. The addition extends west of the '
    'coarse CIA 2004 map stroke by 9.303 km2, maximum width 1.363 km, and west of the '
    'approximate UN 2011 line by 20.626 km2, maximum width 1.794 km. The full western edge '
    'has a maximum 6.256 km separation from the sampled approximate UN line. These screens '
    'do not prove zero Pakistan-administered inclusion or precise Line of Control accuracy. '
    'Map registration residuals and settlement match percentages are not boundary accuracy.'
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def wkb_sha(geometry):
    return hashlib.sha256(shapely.to_wkb(geometry, byte_order=1)).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--datameet', type=Path, required=True, help='Original india_pc_2019.shp with sidecars')
    parser.add_argument('--blocks', type=Path, required=True, help='Original PMGSY Bound_Block/JammuAndKashmir.zip')
    parser.add_argument('--output', type=Path, required=True, help='Output GeoParquet')
    args = parser.parse_args()
    receipts = {}
    for suffix, expected in DATAMEET_HASHES.items():
        source = args.datameet.with_suffix(suffix)
        actual = sha(source)
        require(actual == expected, f'Unreviewed DataMeet input: {source.name}')
        receipts[source.name] = actual
    require(sha(args.blocks) == BLOCK_ARCHIVE_HASH, 'Unreviewed PMGSY block archive')
    receipts[args.blocks.name] = BLOCK_ARCHIVE_HASH

    original = gpd.read_file(args.datameet)
    blocks = gpd.read_file('zip://' + str(args.blocks.resolve()))
    require(original.crs is not None and original.crs.to_epsg() == 4326, 'DataMeet source CRS must be EPSG:4326')
    require(blocks.crs is not None and blocks.crs.to_epsg() == 4326, 'PMGSY source CRS must be EPSG:4326')
    selected_base = original[(original.ST_CODE == '01') & (original.PC_CODE == 6) & (original.PC_NAME == 'JAMMU')]
    selected_blocks = blocks[blocks.BLOCK_ID.isin([4348, 7934])].copy()
    require(len(selected_base) == 1, 'Expected one Jammu base polygon')
    require(len(selected_blocks) == 2 and set(selected_blocks.BLOCK_ID) == {4348, 7934}, 'Expected both reviewed Rajouri blocks')
    require(set(selected_blocks.DISTRICT_I.astype(int)) == {453}, 'Unexpected source district identity')
    base = selected_base.geometry.iloc[0]
    require(wkb_sha(base) == SOURCE_GEOMETRY_HASHES['base'], 'Base geometry differs from reviewed source')
    for _, block in selected_blocks.iterrows():
        require(block.geometry.is_valid, 'Invalid source block geometry')
        require(wkb_sha(block.geometry) == SOURCE_GEOMETRY_HASHES[int(block.BLOCK_ID)], 'Block geometry differs from reviewed source')

    # Preserve the full base; add whole existing blocks. No fitting or clipping.
    candidate = base.union(selected_blocks.geometry.union_all())
    require(candidate.is_valid and candidate.geom_type == 'Polygon', 'Expected one valid research polygon')
    require(len(candidate.interiors) == 0, 'Unexpected candidate interior hole')
    require(base.difference(candidate).is_empty, 'The complete source base must be retained')
    require(wkb_sha(candidate) == CANDIDATE_WKB_HASH, 'Rebuild differs from the independently reviewed candidate')
    frame = gpd.GeoDataFrame([{
        'state_code': 'S09', 'pc_no': 6, 'pc_name': 'Jammu',
        'state': 'Jammu and Kashmir',
        'identity_reference_year': 2004,
        'historical_membership_basis': '1976 framework: Jammu, Rajouri and Poonch districts as at 1 August 1975; ECI 2008 order physical page 166',
        'fixed_boundary_series': True,
        'geometry_repaired': True,
        'geometry_repair_method': 'Unchanged DataMeet Jammu union PMGSY Rajouri blocks 4348 Nowshera and 7934 Qila Darhal',
        'exact_historical_extent_verified': False,
        'exact_administered_boundary_verified': False,
        'source_crs': 'EPSG:4326',
        'coordinate_operation': 'None; both source CRS metadata were already EPSG:4326',
        'datameet_file_revision_date': '2019-04-02',
        'pmgsy_file_revision_date': '2022-02-23',
        'geometry_observation_date': 'Unknown; source file dates are not survey dates',
        'datameet_source_commit': '78995e7e2e834fcce9fbc4394a2a3b10d628c3e3',
        'pmgsy_source_commit': '3eb608c0cb2c7fe64a6f79233a80e4e91ddf7526',
        'datameet_shp_sha256': DATAMEET_HASHES['.shp'],
        'pmgsy_blocks_sha256': BLOCK_ARCHIVE_HASH,
        'source_attribution': 'DataMeet Trust, CC BY-SA 2.5 India; Ministry of Rural Development, 2022, Government Open Data License India',
        'geometry_scope': 'Coarse fixed research footprint; exact historical and administered extents unverified',
        'geometry_caution': CAUTIONS,
        'geometry': candidate,
    }], crs=4326)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(args.output, index=False)
    stored = gpd.read_parquet(args.output)
    require(wkb_sha(stored.geometry.iloc[0]) == CANDIDATE_WKB_HASH, 'GeoParquet round-trip changed geometry')
    print(json.dumps({
        'output': str(args.output), 'output_sha256': sha(args.output),
        'candidate_wkb_sha256': CANDIDATE_WKB_HASH,
        'source_files_sha256': receipts,
        'geometry_repaired': True,
        'exact_historical_extent_verified': False,
        'exact_administered_boundary_verified': False,
        'area_sq_km_utm43': float(frame.to_crs(32643).area.iloc[0] / 1e6),
        'caution': CAUTIONS,
    }, indent=2))


if __name__ == '__main__':
    main()
