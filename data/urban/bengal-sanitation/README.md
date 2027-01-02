# West Bengal Community Toilets and Waste Collection Points

The two maps locate 1,842 community toilets and 7,030 waste collection points in West Bengal.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/urban-bengal-sanitation/)

## Downloads

Files starting with raw- are unchanged source downloads. Files starting with cleaned- contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-community-toilets-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sanitation-2027-01/cleaned-community-toilets-index.csv) | 1,943 | CSV | 209 KB |
| [cleaned-community-toilets.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sanitation-2027-01/cleaned-community-toilets.gpkg.zip) | 1,842 | GeoPackage · ZIP | 102 KB |
| [cleaned-community-toilets.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sanitation-2027-01/cleaned-community-toilets.parquet) | 1,842 | GeoParquet | 58 KB |
| [cleaned-waste-collection-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sanitation-2027-01/cleaned-waste-collection-index.csv) | 7,451 | CSV | 791 KB |
| [cleaned-waste-collection.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sanitation-2027-01/cleaned-waste-collection.gpkg.zip) | 7,030 | GeoPackage · ZIP | 349 KB |
| [cleaned-waste-collection.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sanitation-2027-01/cleaned-waste-collection.parquet) | 7,030 | GeoParquet | 181 KB |
| [raw-community-toilets.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sanitation-2027-01/raw-community-toilets.parquet) | 1,943 | GeoParquet | 117 KB |
| [raw-waste-collection.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bengal-sanitation-2027-01/raw-waste-collection.parquet) | 7,451 | GeoParquet | 436 KB |

## Reading the data

One point per checked location within each service directory.

Join source_row within one directory. The first row is 1. The material field describes waste type. Entries marked temporary or permanent in that field and zero ward numbers are blank. Operating status and seat counts are omitted.

## Checks

The maps collapse 94 repeated toilet records and 100 repeated waste records. They exclude 325 entries at shared positions, two outside West Bengal and one with an uncertain district. Each original geometry contains a single point.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw GeoParquet downloads, [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/bengal_sanitation.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/bengal_sanitation.py source output
```

## Sources

- [West Bengal Community Toilets and Waste Collection Points source files](https://github.com/ramSeraph/indian_facilities/releases/tag/urban-sanitation)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

West Bengal AMRUT via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
