# Urban Solid Waste Facilities

39,840 Swachh Bharat Mission records covering dumpsites, landfills, processing plants, transfer stations, storage sites and bulk waste locations.

## Downloads

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [bulkwaste.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solid-waste-2026-12/bulkwaste.gpkg.zip) | 10,815 | GeoPackage · ZIP | 593 KB |
| [bulkwaste.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solid-waste-2026-12/bulkwaste.parquet) | 10,815 | GeoParquet | 336 KB |
| [dumpsites.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solid-waste-2026-12/dumpsites.gpkg.zip) | 2,286 | GeoPackage · ZIP | 366 KB |
| [dumpsites.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solid-waste-2026-12/dumpsites.parquet) | 2,286 | GeoParquet | 318 KB |
| [landfills.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solid-waste-2026-12/landfills.gpkg.zip) | 982 | GeoPackage · ZIP | 155 KB |
| [landfills.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solid-waste-2026-12/landfills.parquet) | 982 | GeoParquet | 140 KB |
| [processing-plants.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solid-waste-2026-12/processing-plants.gpkg.zip) | 19,186 | GeoPackage · ZIP | 1.2 MB |
| [processing-plants.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solid-waste-2026-12/processing-plants.parquet) | 19,186 | GeoParquet | 695 KB |
| [secondary-storages.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solid-waste-2026-12/secondary-storages.gpkg.zip) | 5,433 | GeoPackage · ZIP | 646 KB |
| [secondary-storages.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solid-waste-2026-12/secondary-storages.parquet) | 5,433 | GeoParquet | 487 KB |
| [transfer-stations.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solid-waste-2026-12/transfer-stations.gpkg.zip) | 1,138 | GeoPackage · ZIP | 159 KB |
| [transfer-stations.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solid-waste-2026-12/transfer-stations.parquet) | 1,138 | GeoParquet | 136 KB |

## Reading the data

Processing plants and bulk waste locations are points. Dumpsites, landfills, secondary storage and transfer stations are polygons. Use plant_status with design_capacity and design_capacity_unit. Facilities under construction can appear in the source. Rows with identical geometry and published attributes are combined within each layer.

The source_row field gives the one-based row in the input GeoParquet file. The same_geometry flag marks shared geometry. The map_state field uses DataMeet boundaries. The check_state flag marks labels that need review, including historical names and boundary changes.

## Checks

Checked six source layers. Repaired invalid rings where a polygon survived, excluded collapsed features and checked every retained geometry. Shared coordinates alone did not trigger removal.

The country check uses the DataMeet SOI outline. Polygon checks use an interior point. For recognised state labels, the distance check excludes points more than 0.1 degree beyond the state boundary.

[File sizes and SHA-256 checksums](metadata.json)

## Sources

- [Swachh Bharat Mission Urban via Indian Open Maps](https://github.com/ramSeraph/indian_facilities/releases/tag/urban-sanitation)
- [Swachh Bharat Mission Urban](https://sbmurban.org/)
- [Country and state outlines](https://github.com/datameet/maps)

## Terms

Indian Open Maps applies CC0 to its compilation. Credit DataMeet and the original providers. DataMeet outlines are CC BY 4.0. Original agency terms still apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/urban-solid-waste/)
