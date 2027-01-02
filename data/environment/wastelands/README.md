# Wasteland Classes, 2005 and 2008-09

Two Bhuvan maps contain 1,305,182 polygons across scrub, degraded forest, saline land and other wasteland classes. Coverage and class definitions differ between editions.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/env-wastelands/)

## Downloads

Choose one GIS format and use all its numbered parts. Both formats use WGS84 longitude and latitude. GeoParquet uses the default OGC:CRS84 and GeoPackage uses EPSG:4326. Each CSV counts input rows by file and result. Repair and boundary counts refer to mapped records.

Raw links open the publisher’s original files. Save them under the names shown here to rebuild the cleaned files.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-wastelands-01.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-wastelands-2027-01/cleaned-wastelands-01.gpkg.zip) | 573,406 | GeoPackage · ZIP | 805.9 MB |
| [cleaned-wastelands-01.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-wastelands-2027-01/cleaned-wastelands-01.parquet) | 573,406 | GeoParquet | 913.8 MB |
| [cleaned-wastelands-02.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-wastelands-2027-01/cleaned-wastelands-02.gpkg.zip) | 476,207 | GeoPackage · ZIP | 805.8 MB |
| [cleaned-wastelands-02.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-wastelands-2027-01/cleaned-wastelands-02.parquet) | 476,207 | GeoParquet | 926.4 MB |
| [cleaned-wastelands-03.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-wastelands-2027-01/cleaned-wastelands-03.gpkg.zip) | 255,569 | GeoPackage · ZIP | 278.1 MB |
| [cleaned-wastelands-03.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-wastelands-2027-01/cleaned-wastelands-03.parquet) | 255,569 | GeoParquet | 312.2 MB |
| [cleaned-wastelands-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-wastelands-2027-01/cleaned-wastelands-index.csv) | 14 | CSV | 931 B |
| [raw-Bhuvan_Wastelands_2005.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/degradation/Bhuvan_Wastelands_2005.parquet) | 612,624 | GeoParquet | 884.5 MB |
| [raw-Bhuvan_Wastelands_50K_0809.00.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/degradation/Bhuvan_Wastelands_50K_0809.00.parquet) | 414,694 | GeoParquet | 1.2 GB |
| [raw-Bhuvan_Wastelands_50K_0809.01.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/degradation/Bhuvan_Wastelands_50K_0809.01.parquet) | 415,924 | GeoParquet | 861.8 MB |

## Reading the data

One footprint per edition and classification. The 2005 file uses the year in the source filename. The National Remote Sensing Centre identifies the later survey as 2008-09.

Use source_file and source_row to find the original record. Row numbers start at 1. Read class_code as text to keep leading zeroes. Six code fields and seven label fields in the 2005 file are combined into one pair. The editions do not support a direct comparison of class totals.

## Checks

The map excludes 138,060 of 1,443,242 records (878 records with conflicting labels, 24,679 repeated shapes, 111,437 non-wasteland reference areas, 1,027 outside the India outline and 39 unresolved shapes). Repairs to 2,295 mapped polygons changed area by at most 1% in EPSG:6933. The 2,447 features marked crosses_outline retain their full source extent.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw files in the source folder. Run the [build script](../../../scripts/release_layers/wastelands.py) from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/wastelands.py source output
```

## Sources

- [Degradation](https://github.com/ramSeraph/indian_land_features/releases/tag/degradation) · National Remote Sensing Centre, ISRO, via Bhuvan via Indian Open Maps
- [Wastelands Atlas](https://www.nrsc.gov.in/nrscnew/resources_atlas_wastelands.php?lang_code=en) · National Remote Sensing Centre
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) · Survey of India and DataMeet

National Remote Sensing Centre, ISRO, via Bhuvan via Indian Open Maps. Credit to the DataMeet community. Outline check uses Survey of India. Original source terms apply.
