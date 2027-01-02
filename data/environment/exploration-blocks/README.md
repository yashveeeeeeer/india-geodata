# Mineral Exploration Blocks

The map covers 7,335 mineral exploration records with commodity, exploration stage and reported years. Several reports can cover the same ground.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/env-exploration-blocks/)

## Downloads

Raw links open the publisher’s original files. Save them under the names shown here to rebuild the cleaned files.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-exploration-blocks-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-exploration-blocks-2027-01/cleaned-exploration-blocks-index.csv) | 18,231 | CSV | 1.0 MB |
| [cleaned-exploration-blocks.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-exploration-blocks-2027-01/cleaned-exploration-blocks.gpkg.zip) | 7,335 | GeoPackage · ZIP | 753 KB |
| [cleaned-exploration-blocks.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-exploration-blocks-2027-01/cleaned-exploration-blocks.parquet) | 7,335 | GeoParquet | 534 KB |
| [raw-exploration-blocks.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/mining/NGDR_Mining_Exploration_Blocks.parquet) | 18,231 | GeoParquet | 3.0 MB |

## Reading the data

One distinct block record per source subid.

Use block_record to join the map to the index. Each input_row links to the retained source_row. Count reports by report_id. Exploration records do not establish mining rights or production.

## Checks

All fields match within each repeated record. Collapsing 10,893 repeats leaves 7,338 records. Three lie outside the outline and 264 cross it. Overlapping areas cannot be added. Block 704 lists 0004 for both years. Both fields are blank in the cleaned files.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw files in the source folder. Run the [build script](../../../scripts/release_layers/exploration_blocks.py) from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/exploration_blocks.py source output
```

## Sources

- [Mining](https://github.com/ramSeraph/indian_land_features/releases/tag/mining) · National Geoscience Data Repository via Indian Open Maps
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) · Survey of India and DataMeet

National Geoscience Data Repository via Indian Open Maps. Credit to the DataMeet community. Outline check uses Survey of India. Original source terms apply.
