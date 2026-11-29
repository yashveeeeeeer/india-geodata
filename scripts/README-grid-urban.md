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

### Power v2: minor distribution lines

The 2026-11-27 v2 edition adds `power=minor_line` from the same source PBF, within the existing power-grid collection. Original January and November editions remain immutable and selectable. Version ordering uses source date first, then edition revision, so v2 is the default for November without presenting the publication date as a new observation date.

```sh
python scripts/extract-power-grid.py --source .cache/grid-urban/sources/india-261127.osm.pbf --date 2026-11-27 --output .cache/power-minor/extracted --include-minor-lines
python scripts/build-grid-urban.py --sources .cache/grid-urban/sources --extracted .cache/power-minor/extracted --output .cache/power-minor/release --snapshot-date 2026-11-29 --release-tag power-grid-2026-11-27-v2 --power-date 2026-11-27 --include-minor-lines --register
```

The separate extraction directory prevents reuse of a cached subset that excluded minor lines. Receipts also check the selected tags. [OSM defines minor lines](https://wiki.openstreetmap.org/wiki/Tag:power%3Dminor_line) as distribution lines, usually carried on poles. No voltage threshold, operating status or national completeness is inferred. ODbL and contributor attribution are retained.

Every source way appears at most once. New minor-line candidates sharing a nonzero line segment with the existing network or another minor line are withheld for review. Point crossings and shared endpoints are retained. This conservative filter avoids treating ambiguous coincident circuits as verified additions or modifying their geometry. Excluded IDs, original tags, overlap fractions and counterpart IDs are recorded in provenance. Previously published non-minor records are preserved.

CSV and GeoJSON include the new records with `power=minor_line` and `layer=minor_distribution_lines`. GeoPackage has a corresponding layer alongside the original three layers. CSV remains the first option for every edition.

GHSL centres are selected with the publisher's India country label, checked against its second country field, and retained whole so the statistics still describe the published boundaries. Native metric-coordinate repairs are accepted only within 0.01 metres boundary displacement and 0.01 square metres area change. Repaired records are flagged. All additional thematic tables must have exactly the same unique centre IDs and source geometry as the primary layer. They are exported as linked non-spatial tables, avoiding repeated polygons and conflicting flattened column names. The source global centroid layer is not needed for the polygon product.

CSV ZIP is first, followed by GeoPackage ZIP and GeoJSON ZIP. All formats contain equivalent primary features and linked statistics. Exports are read back to check IDs, geometry, attributes, nulls and thematic-table joins. Detailed validation is in provenance, outside the page's short coverage note.

Publish the compressed user downloads, per-edition provenance and edition registry as release assets. Source URLs, versions, hashes and original manuals permit source tracing. Retain downloaded source files locally. Never overwrite an existing dated asset. The registry keeps old versions selectable, rejects changed content under an existing edition ID and skips unchanged content.

## Smaller town clusters

The existing Urban Settlement Extents card also offers a separate **Smaller town clusters** layer. It is not a new version of UCDB and does not add another catalog card. Version selection is scoped to the selected layer; each layer defaults to CSV.

```sh
python scripts/build-small-settlements.py --cache .cache/grid-gaps --output .cache/grid-gaps/release --snapshot-date 2026-11-29 --release-tag settlement-gaps-2026-11-29 --register
python -m unittest discover -s tests -p 'test_grid*.py'
python scripts/generate-catalog.py
```

The script checks the source archive and copyright notice against reviewed SHA-256 hashes. It uses **GHS-SMOD R2023A V2.0**, since V1.0 is marked obsolete by the publisher. It polygonises classes 22 and 23 using four-neighbour connectivity, without resampling the 2025 modelled 1 km grid. The source manual's printed page 51 defines dense clusters as 5,000 to below 50,000 people and semi-dense clusters as at least 2,500 people within urban clusters. Rural and peri-urban classes are not included.

Checks cover raster round trips, country clipping, valid unique geometry, no area overlap with existing UCDB centres, and CSV/GPKG/GeoJSON read-back equivalence. Tiny reprojection wedges may be removed against the exact published centre polygons and are recorded per row. No settlement names or population totals are invented. The original manual and copyright notice accompany every download. Definitions and source selection are in `data/urban/settlement-extents/README-town-clusters.md`; the power-source comparison is in `data/energy/power-grid/source-review-2026-11-29.md`.
