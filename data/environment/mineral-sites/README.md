# Mineral Occurrences and Critical Minerals

Three maps cover 329 critical mineral records, 2,554 mineral map records and 430 metallogenic points. The series overlap.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/env-mineral-sites/)

## Downloads

Files starting with raw- are unchanged source downloads. Files starting with cleaned- contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-critical-minerals-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mineral-sites-2027-01/cleaned-critical-minerals-index.csv) | 590 | CSV | 68 KB |
| [cleaned-critical-minerals.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mineral-sites-2027-01/cleaned-critical-minerals.gpkg.zip) | 329 | GeoPackage · ZIP | 28 KB |
| [cleaned-critical-minerals.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mineral-sites-2027-01/cleaned-critical-minerals.parquet) | 329 | GeoParquet | 27 KB |
| [cleaned-metallogenic-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mineral-sites-2027-01/cleaned-metallogenic-index.csv) | 491 | CSV | 71 KB |
| [cleaned-metallogenic.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mineral-sites-2027-01/cleaned-metallogenic.gpkg.zip) | 430 | GeoPackage · ZIP | 32 KB |
| [cleaned-metallogenic.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mineral-sites-2027-01/cleaned-metallogenic.parquet) | 430 | GeoParquet | 30 KB |
| [cleaned-mineral-map-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mineral-sites-2027-01/cleaned-mineral-map-index.csv) | 5,476 | CSV | 697 KB |
| [cleaned-mineral-map.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mineral-sites-2027-01/cleaned-mineral-map.gpkg.zip) | 2,554 | GeoPackage · ZIP | 176 KB |
| [cleaned-mineral-map.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mineral-sites-2027-01/cleaned-mineral-map.parquet) | 2,554 | GeoParquet | 112 KB |
| [raw-critical-minerals.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mineral-sites-2027-01/raw-critical-minerals.parquet) | 590 | GeoParquet | 51 KB |
| [raw-metallogenic.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mineral-sites-2027-01/raw-metallogenic.parquet) | 491 | GeoParquet | 50 KB |
| [raw-mineral-map.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-mineral-sites-2027-01/raw-mineral-map.parquet) | 5,476 | GeoParquet | 337 KB |

## Reading the data

One mineral label per position within each series. Every source entry appears in an index.

Join map_row in each index to source_row in the matching map. The first source row is 1. Repeated records keep their locality names in the index. State spellings are compared after normalization. A source state of Leh requires a match in Leh district, Ladakh.

## Checks

The maps collapse 2,551 repeated mineral and position pairs within the three series. They exclude 446 coordinate conflicts, 135 unconfirmed states, 86 missing mineral labels and 26 outline or district conflicts. Source positions can represent broad deposits. Reserve and grade fields lack comparable units.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw GeoParquet downloads, [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/mineral_sites.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/mineral_sites.py source output
```

## Sources

- [Mineral Occurrences and Critical Minerals source files](https://github.com/ramSeraph/indian_land_features/releases/tag/mining)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

National Geoscience Data Repository and National Centre of Geo-Informatics via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
