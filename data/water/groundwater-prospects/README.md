# Groundwater Prospects and Geological Structures

Bhuvan maps 819,687 groundwater prospect units and 831,215 structural lines. The separate layers describe terrain, geology and features such as faults and fractures.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/water-groundwater-prospects/)

## Downloads

Choose one GIS format and use all its numbered parts. Both formats use WGS84 longitude and latitude. GeoParquet uses the default OGC:CRS84 and GeoPackage uses EPSG:4326. Each CSV counts input rows by file and result. Repair and boundary counts refer to mapped records.

Raw links open the publisher’s original files. Save them under the names shown here to rebuild the cleaned files.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-groundwater-prospects-01.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-prospects-2027-01/cleaned-groundwater-prospects-01.gpkg.zip) | 174,848 | GeoPackage · ZIP | 764.8 MB |
| [cleaned-groundwater-prospects-01.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-prospects-2027-01/cleaned-groundwater-prospects-01.parquet) | 174,848 | GeoParquet | 873.5 MB |
| [cleaned-groundwater-prospects-02.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-prospects-2027-01/cleaned-groundwater-prospects-02.gpkg.zip) | 174,955 | GeoPackage · ZIP | 760.0 MB |
| [cleaned-groundwater-prospects-02.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-prospects-2027-01/cleaned-groundwater-prospects-02.parquet) | 174,955 | GeoParquet | 884.6 MB |
| [cleaned-groundwater-prospects-03.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-prospects-2027-01/cleaned-groundwater-prospects-03.gpkg.zip) | 358,227 | GeoPackage · ZIP | 739.8 MB |
| [cleaned-groundwater-prospects-03.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-prospects-2027-01/cleaned-groundwater-prospects-03.parquet) | 358,227 | GeoParquet | 806.7 MB |
| [cleaned-groundwater-prospects-04.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-prospects-2027-01/cleaned-groundwater-prospects-04.gpkg.zip) | 111,657 | GeoPackage · ZIP | 343.5 MB |
| [cleaned-groundwater-prospects-04.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-prospects-2027-01/cleaned-groundwater-prospects-04.parquet) | 111,657 | GeoParquet | 385.4 MB |
| [cleaned-groundwater-prospects-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-prospects-2027-01/cleaned-groundwater-prospects-index.csv) | 9 | CSV | 707 B |
| [cleaned-groundwater-structures-01.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-prospects-2027-01/cleaned-groundwater-structures-01.gpkg.zip) | 831,215 | GeoPackage · ZIP | 71.8 MB |
| [cleaned-groundwater-structures-01.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-prospects-2027-01/cleaned-groundwater-structures-01.parquet) | 831,215 | GeoParquet | 45.3 MB |
| [cleaned-groundwater-structures-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-prospects-2027-01/cleaned-groundwater-structures-index.csv) | 6 | CSV | 470 B |
| [raw-Bhuvan_Groundwater_Prospects_LGEOM.00.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/groundwater-prospects/Bhuvan_Groundwater_Prospects_LGEOM.00.parquet) | 408,657 | GeoParquet | 1.7 GB |
| [raw-Bhuvan_Groundwater_Prospects_LGEOM.01.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/groundwater-prospects/Bhuvan_Groundwater_Prospects_LGEOM.01.parquet) | 411,895 | GeoParquet | 867.8 MB |
| [raw-Bhuvan_Groundwater_Prospects_STRU.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/groundwater-prospects/Bhuvan_Groundwater_Prospects_STRU.parquet) | 859,695 | GeoParquet | 68.6 MB |

## Reading the data

One mapped polygon or structural line. The symbol and lg fields follow the source legend. Well depth and yield text can use different units across states.

Use source_file and source_row to find the original record. Row numbers start at 1. Treat the lg fields as reported text. Dashes used for blanks are removed. The line layer distinguishes inferred structures where labelled. These maps cannot predict yield at a well site.

## Checks

The map excludes 29,345 of 1,680,247 records (645 records with conflicting labels, 28,001 repeated shapes, 2 records with invalid coordinates, 693 outside the India outline and 4 unresolved shapes). Repairs to 202 mapped polygons changed area by at most 1% in EPSG:6933. The 5,193 features marked crosses_outline retain their full source extent.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw files in the source folder. Run the [build script](../../../scripts/release_layers/groundwater_prospects.py) from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/groundwater_prospects.py source output
```

## Sources

- [Groundwater prospects](https://github.com/ramSeraph/indian_land_features/releases/tag/groundwater-prospects) · National Remote Sensing Centre, ISRO, via Bhuvan via Indian Open Maps
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) · Survey of India and DataMeet

National Remote Sensing Centre, ISRO, via Bhuvan via Indian Open Maps. Credit to the DataMeet community. Outline check uses Survey of India. Original source terms apply.
