# Textile Parks, Cotton Markets and Ginning Factories

Locations of 73 textile parks, 535 cotton markets and 2,096 ginning and pressing factories. Each list includes a separate record index.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-textiles/)

## Downloads

Raw links open the original files on Indian Open Maps’ GitHub releases. The file raw-sources.csv lists their URLs, sizes and SHA-256 checksums. Cleaned files are on this release.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-cotton-factories-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-textiles-2027-01/cleaned-cotton-factories-index.csv) | 2,466 | CSV | 243 KB |
| [cleaned-cotton-factories.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-textiles-2027-01/cleaned-cotton-factories.gpkg.zip) | 2,096 | GeoPackage · ZIP | 132 KB |
| [cleaned-cotton-factories.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-textiles-2027-01/cleaned-cotton-factories.parquet) | 2,096 | GeoParquet | 86 KB |
| [cleaned-cotton-markets-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-textiles-2027-01/cleaned-cotton-markets-index.csv) | 692 | CSV | 55 KB |
| [cleaned-cotton-markets.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-textiles-2027-01/cleaned-cotton-markets.gpkg.zip) | 535 | GeoPackage · ZIP | 39 KB |
| [cleaned-cotton-markets.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-textiles-2027-01/cleaned-cotton-markets.parquet) | 535 | GeoParquet | 32 KB |
| [cleaned-textile-parks-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-textiles-2027-01/cleaned-textile-parks-index.csv) | 76 | CSV | 11 KB |
| [cleaned-textile-parks.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-textiles-2027-01/cleaned-textile-parks.gpkg.zip) | 73 | GeoPackage · ZIP | 10 KB |
| [cleaned-textile-parks.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-textiles-2027-01/cleaned-textile-parks.parquet) | 73 | GeoParquet | 17 KB |
| [raw-cotton-factories.parquet](https://github.com/ramSeraph/indian_industries/releases/download/textiles/GatiShakti_Ginning_and_Pressing_Factories.parquet) | 2,466 | GeoParquet | 287 KB |
| [raw-cotton-markets.parquet](https://github.com/ramSeraph/indian_industries/releases/download/textiles/GatiShakti_CCI_APMCs.parquet) | 692 | GeoParquet | 102 KB |
| [raw-sources.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-textiles-2027-01/raw-sources.csv) | 3 | CSV | 796 bytes |
| [raw-textile-parks.parquet](https://github.com/ramSeraph/indian_industries/releases/download/textiles/GatiShakti_Textile_Parks.parquet) | 76 | GeoParquet | 45 KB |

## Reading the data

One entry per source row in each index. Maps contain distinct checked points within each list.

Join source_row within a list. The first source row is 1. The district fields describe the point and may differ from older directory labels. A site in two lists may serve more than one purpose. Market arrivals and factory capacities lack confirmed units and are omitted.

## Checks

Three park locations disagree with their reported states. One factory record repeats in full. The maps exclude 157 market records and 365 factory records at shared coordinates. Four more factory points fail the outline or district check. The indexes retain these rows without mapped coordinates.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Use the [publisher download script](../../../scripts/release_layers/publisher.py) with raw-sources.csv to save and verify the listed files.

```sh
python scripts/release_layers/publisher.py raw-sources.csv source
```

Place [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/textiles.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/textiles.py source output
```

## Sources

- [Textile Parks, Cotton Markets and Ginning Factories source files](https://github.com/ramSeraph/indian_industries/releases/tag/textiles)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

Ministry of Textiles through PM GatiShakti via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
