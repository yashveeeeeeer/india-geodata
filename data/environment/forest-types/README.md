# Forest Type Map

The PARIVESH map contains 3,320,743 polygons classified by forest type. The source also identifies trees outside forests and plantations.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/env-forest-types/)

## Downloads

Choose one GIS format and use all its numbered parts. Both formats use WGS84 longitude and latitude. GeoParquet uses the default OGC:CRS84 and GeoPackage uses EPSG:4326. Each CSV counts input rows by file and result. Repair and boundary counts refer to mapped records.

Raw links open the publisher’s original files. Save them under the names shown here to rebuild the cleaned files.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-forest-types-01.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-forest-types-2027-01/cleaned-forest-types-01.gpkg.zip) | 1,274,192 | GeoPackage · ZIP | 583.1 MB |
| [cleaned-forest-types-01.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-forest-types-2027-01/cleaned-forest-types-01.parquet) | 1,274,192 | GeoParquet | 594.2 MB |
| [cleaned-forest-types-02.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-forest-types-2027-01/cleaned-forest-types-02.gpkg.zip) | 1,449,467 | GeoPackage · ZIP | 568.7 MB |
| [cleaned-forest-types-02.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-forest-types-2027-01/cleaned-forest-types-02.parquet) | 1,449,467 | GeoParquet | 564.0 MB |
| [cleaned-forest-types-03.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-forest-types-2027-01/cleaned-forest-types-03.gpkg.zip) | 597,084 | GeoPackage · ZIP | 278.1 MB |
| [cleaned-forest-types-03.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-forest-types-2027-01/cleaned-forest-types-03.parquet) | 597,084 | GeoParquet | 274.3 MB |
| [cleaned-forest-types-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-forest-types-2027-01/cleaned-forest-types-index.csv) | 3 | CSV | 207 B |
| [raw-forest-types.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/forests/Bharatmaps_Parivesh_Forest_Type_Mapping.parquet) | 3,323,271 | GeoParquet | 1.4 GB |

## Reading the data

One retained polygon per footprint. A forest type label does not establish legal forest status.

Use source_file and source_row to find the original record. Row numbers start at 1. Use class_code with forest_type. Code 201 combines trees outside forests and plantations. The original score has no verified scale and is left out of the cleaned map.

## Checks

The map excludes 2,528 of 3,323,271 records (2,513 outside the India outline and 15 unresolved shapes). Repairs to 494,898 mapped polygons changed area by at most 1% in EPSG:6933. The 14,057 features marked crosses_outline retain their full source extent.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw files in the source folder. Run the [build script](../../../scripts/release_layers/forest_types.py) from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/forest_types.py source output
```

## Sources

- [Forests](https://github.com/ramSeraph/indian_land_features/releases/tag/forests) · PARIVESH via BharatMaps via Indian Open Maps
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) · Survey of India and DataMeet

PARIVESH via BharatMaps via Indian Open Maps. Credit to the DataMeet community. Outline check uses Survey of India. Original source terms apply.
