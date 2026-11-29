# Power-grid and urban-centre downloads

These two collections extend Energy and Urban. Power plants and municipal boundaries remain separate concepts. No existing collection is republished as a new card.

## Sources and dates

- [Geofabrik India](https://download.geofabrik.de/asia/india.html), OpenStreetMap contributors, ODbL 1.0. The first publication uses 2026-01-01 and 2026-11-27 extracts. Source MD5 and local SHA-256 digests are checked. Source dates represent extract editions, not infrastructure construction or observation dates.
- [GHSL UCDB](https://human-settlement.emergency.copernicus.eu/download.php?ds=ucdb), European Commission / JRC. R2024A v1.2, published in 2026, represents urban centres at the 2025 reference epoch. The source documentation defines centres using the 1 km grid, population-density and 50,000-person thresholds. Attributes have different reference years, including estimates and projections. The [GHSL reuse policy](https://human-settlement.emergency.copernicus.eu/GHSLWeGenerateData.php) permits reuse under CC BY 4.0. Original manuals and the source reuse notice accompany downloads unchanged.

## Rebuild

```sh
python -m pip install -r requirements-grid-urban.txt
python scripts/fetch-grid-urban.py --output .cache/grid-urban/sources --osm-dates 2026-01-01 2026-11-27
python scripts/extract-power-grid.py --source .cache/grid-urban/sources/india-260101.osm.pbf --date 2026-01-01 --output .cache/grid-urban/extracted
python scripts/extract-power-grid.py --source .cache/grid-urban/sources/india-261127.osm.pbf --date 2026-11-27 --output .cache/grid-urban/extracted
python scripts/build-grid-urban.py --sources .cache/grid-urban/sources --extracted .cache/grid-urban/extracted --output .cache/grid-urban/release --snapshot-date 2026-11-29 --release-tag grid-urban-2026-11-29 --register
python scripts/validate-metadata.py
python scripts/generate-catalog.py
python -m unittest discover -s tests -p test_grid_urban.py
node --test tests/grid-urban-downloads.test.js
```

The power extractor completes node and way references before assembling shapes. It selects `power=line`, `power=cable` and `power=substation`. A closed power line remains a line. Substation nodes remain points; closed ways and valid multipolygon relations yield polygons. Open ways or site/group relations are never turned into invented polygons. Unassembled and invalid objects are accounted for in provenance. Geometry is clipped to the pinned repository India composite outline. Separate source objects can describe coincident circuits, so distinct OSM IDs are retained with their original tags.

GHSL centres are selected with the publisher's India country label, checked against its second country field, and retained whole so the statistics still describe the published boundaries. Native metric-coordinate repairs are accepted only within 0.01 metres boundary displacement and 0.01 square metres area change. Repaired records are flagged. All additional thematic tables must have exactly the same unique centre IDs and source geometry as the primary layer. They are exported as linked non-spatial tables, avoiding repeated polygons and conflicting flattened column names. The source global centroid layer is not needed for the polygon product.

CSV ZIP is first, followed by GeoPackage ZIP and GeoJSON ZIP. All formats contain equivalent primary features and linked statistics. Exports are read back to check IDs, geometry, attributes, nulls and thematic-table joins. Detailed validation is in provenance, outside the page's short coverage note.

Publish the compressed user downloads, per-edition provenance and edition registry as release assets. Source URLs, versions, hashes and original manuals permit source tracing. Retain downloaded source files locally. Never overwrite an existing dated asset. The registry keeps old versions selectable, rejects changed content under an existing edition ID and skips unchanged content.
