# Geomorphology of India, 1:250,000

Landforms and water bodies from the National Geoscience Data Repository. The map contains 489,439 polygons with a detailed description and a shorter legend class.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/env-geomorphology/)

## Downloads

Choose one GIS format and use all its numbered parts. Both formats use WGS84 longitude and latitude. GeoParquet uses the default OGC:CRS84 and GeoPackage uses EPSG:4326. Each CSV counts input rows by file and result. Repair and boundary counts refer to mapped records.

Raw links open the publisher’s original files. Save them under the names shown here to rebuild the cleaned files.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-geomorphology-01.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-geomorphology-2027-01/cleaned-geomorphology-01.gpkg.zip) | 274,910 | GeoPackage · ZIP | 814.8 MB |
| [cleaned-geomorphology-01.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-geomorphology-2027-01/cleaned-geomorphology-01.parquet) | 274,910 | GeoParquet | 948.8 MB |
| [cleaned-geomorphology-02.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-geomorphology-2027-01/cleaned-geomorphology-02.gpkg.zip) | 214,529 | GeoPackage · ZIP | 556.6 MB |
| [cleaned-geomorphology-02.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-geomorphology-2027-01/cleaned-geomorphology-02.parquet) | 214,529 | GeoParquet | 640.5 MB |
| [cleaned-geomorphology-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-geomorphology-2027-01/cleaned-geomorphology-index.csv) | 2 | CSV | 151 B |
| [raw-geomorphology.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/geomorphology/NGDR_Geomorphology_250k.parquet) | 489,593 | GeoParquet | 1.4 GB |

## Reading the data

One mapped unit per distinct footprint. A class may include several landforms.

Join on gid. Use landform for the detailed description and legend for the broader class. The 1:250,000 scale limits local detail.

## Checks

Of 489,593 source polygons, 154 fall outside the India outline. Repairs to 327 mapped polygons changed area by at most 1% in EPSG:6933. The 4,737 features marked crosses_outline retain their full source extent.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw files in the source folder. Run the [build script](../../../scripts/release_layers/geomorphology.py) from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/geomorphology.py source output
```

## Sources

- [Geomorphology](https://github.com/ramSeraph/indian_land_features/releases/tag/geomorphology) · National Geoscience Data Repository via Indian Open Maps
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) · Survey of India and DataMeet

National Geoscience Data Repository via Indian Open Maps. Credit to the DataMeet community. Outline check uses Survey of India. Original source terms apply.
