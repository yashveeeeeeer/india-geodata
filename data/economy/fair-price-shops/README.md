# Fair Price Shops, 2023

The map locates 423,204 public distribution system records. State coverage varies sharply. Several shops can share coordinates.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-fair-price-shops/)

## Downloads

Raw links open the publisher’s original files. Save them under the names shown here to rebuild the cleaned files.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-fair-price-shops-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-fair-price-shops-2027-01/cleaned-fair-price-shops-index.csv) | 423,738 | CSV | 35.7 MB |
| [cleaned-fair-price-shops.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-fair-price-shops-2027-01/cleaned-fair-price-shops.gpkg.zip) | 423,204 | GeoPackage · ZIP | 18.6 MB |
| [cleaned-fair-price-shops.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-fair-price-shops-2027-01/cleaned-fair-price-shops.parquet) | 423,204 | GeoParquet | 8.9 MB |
| [raw-fair-price-shops.parquet](https://github.com/ramSeraph/indian_facilities/releases/download/govt-services/Bharatmaps_DoFD_PDS_2023.parquet) | 423,738 | GeoParquet | 23.9 MB |

## Reading the data

One shop record per source state code and shop code on the map.

Read shop_code and source_state_code as text. Join on source_row. District names and codes describe the checked location. Counts describe this extract only.

## Checks

Source latitude and longitude fields divided by 100 agree with every point to within 0.00000051 degrees. The map keeps the original point precision. Of 423,738 rows, 532 fail location checks. Two rows share a shop key but disagree on village. Both are withheld from the map.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw files in the source folder. Download the district and state files listed in [metadata.json](metadata.json) to the same folder. Run the [build script](../../../scripts/release_layers/fair_price_shops.py) from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/fair_price_shops.py source output
```

## Sources

- [Govt services](https://github.com/ramSeraph/indian_facilities/releases/tag/govt-services) · Department of Food and Public Distribution via BharatMaps via Indian Open Maps
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts) · Local Government Directory and Indian Open Maps
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates) · Survey of India
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) · Survey of India and DataMeet

Department of Food and Public Distribution via BharatMaps via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.
