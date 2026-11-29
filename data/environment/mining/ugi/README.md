# PM GatiShakti / UGI mining leases and blocks

[Map and downloads](https://yashveeeeeeer.github.io/india-geodata/mining/) | [Source portal](https://ugi.pmgatishakti.gov.in/) | [Source evidence](../SOURCES.md) | [Checksums](SHA256SUMS.txt)

Retrieved **29 November 2026** from normal signed-in Query Builder responses for the Ministry of Mines layers. Coverage is complete against the three observed portal inventories, not a claim to every real-world Indian lease. These are concessions and blocks, not imagery footprints or proof of current operation or legal validity.

| Layer | Records | GeoJSON | District ZIP | Source-invalid geometries |
| --- | ---: | --- | --- | ---: |
| Existing major lease concession | 2,575 | [Download](major_lease_concessions.geojson) | [185 groups](major_lease_concessions_by_district.zip) | 28 |
| Existing minor lease concession | 36,864 | [Download](minor_lease_concessions.geojson) | [204 groups](minor_lease_concessions_by_district.zip) | 15 |
| Auctioned /Reserved mineral blocks | 236 | [Download](auctioned_reserved_mineral_blocks.geojson) | [83 groups](auctioned_reserved_mineral_blocks_by_district.zip) | 3 |

[Combined GeoPackage](india_ugi_mining_layers_2026-11-29.gpkg): open in QGIS and select `major_lease_concessions`, `minor_lease_concessions` or `auctioned_reserved_mineral_blocks`. The `ugi_layer_provenance` SQLite table records layer-specific CRS, fields and terms. District ZIPs group by normalized state and district labels without clipping or changing source properties. Null districts remain in unassigned groups. A manifest is included in each ZIP.

## Coordinates and quality

- Major and minor source EWKB embeds **EPSG:4326**. Auction WKB has no embedded SRID and catalogue CRS fields are blank. The auction GeoJSON, preview and combined GeoPackage assign EPSG:4326 provisionally based on longitude/latitude coordinates. No transformation was applied and the source datum remains unknown. A separate [auction GeoPackage with undefined CRS](auctioned_reserved_mineral_blocks_native_crs.gpkg) preserves this uncertainty in its CRS metadata.
- All 39,675 source IDs and every coordinate are retained. No repair, clipping, simplification or constructed polygon was applied. All geometries are nonempty MultiPolygons. The source `gid` ranges are 1..2575, 1..36864 and 1..236 respectively; gids are unique within each layer, not across layers.
- 46 invalid source geometries remain unchanged, flagged by the added boolean `source_geometry_valid`. The minor layer has 84 pairs with identical geometry and distinct IDs, all retained. Positional review flags remain unresolved; see the [capture validation](../ugi-all-layers-validation-summary.json).
- Retrieval date is not the source update, survey, lease-validity or operation date. Universal units for `lease_area` and `block_area` are unverified; preserve explicit units where supplied and do not infer hectares for bare numbers.
- The preview draws exact download coordinates. At small display sizes it uses location markers for visibility; zooming reveals boundaries. Existing site state outlines provide context only. Filters normalize case and whitespace for matching, leaving download labels unchanged.

## Public fields and processing

These files are derivatives of the validated capture. Original response bytes and full source attributes remain unchanged in the private archive. Public files use the explicit field whitelist below; contact details, addresses and lessee-name fields are excluded. Major/minor `mine_name` is also excluded because it can contain an individual lessee's name. Unexplained styling, temporary, survey and other unused fields are omitted. Full lists of retained and omitted field names are in [publication-validation.json](publication-validation.json).

| Layer | Retained source fields |
| --- | --- |
| Major | `gid`, `mine_code`, `state`, `district`, `taluka`, `village_na`, `mineral_na`, `mineral_ca`, `lease_area`, `mode_of_gr` |
| Minor | `gid`, `objectid_1`, `mine_code`, `state`, `district`, `taluka`, `village`, `vil_name11` |
| Auctioned/reserved | `gid`, `mine_code`, `block_name`, `state`, `district`, `taluka_teh`, `village`, `mineral_na`, `mineral_ca`, `block_area`, `mode_of_gr` |

`gid` is the original source identifier, also copied to GeoJSON feature `id`. Geographic labels, mineral categories, mine codes and block names remain as supplied; their authoritative definitions have not been obtained. No mineral is inferred for minor leases where the source has no mineral field. The added `source_geometry_valid` flag is a geometry check, not a legal or operational status.

Packaging is documented in [`scripts/package-ugi-mining.py`](../../../../scripts/package-ugi-mining.py), using geopandas, pyogrio and shapely. It verifies input checksums, exact GeoJSON coordinate/property equality for selected fields, exact GeoPackage geometry round trips, complete IDs, district archive integrity and SQLite integrity. It takes a local validated input directory; it does not log in or retrieve account data.

## Terms

**Source reuse and redistribution terms remain unverified. No open license is claimed for these UGI layers.** Source attribution: Ministry of Mines, PM GatiShakti Public / UGI. Availability through an account, or through these downloads, does not establish permission for a particular reuse. These files are not covered by the website's CC BY 4.0 license, the Maus dataset's CC BY-SA 4.0 license, or a community compiler's CC0 dedication. No source terms have been replaced or relicensed.

This is a community-packaged capture, not a provider-supported public GIS export. [Issue #85](https://github.com/yashveeeeeeer/india-geodata/issues/85) tracks source terms, update dates, field units, positional review and the undeclared auction datum.
