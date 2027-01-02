# Coal and Lignite Mines, 2019-20

Locations for 451 of the 459 coal and lignite mine records compiled by Pai, Zerriffi and Kaluarachchi. The index distinguishes approximate locations from those marked exact.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/energy-coal-mines/)

## Downloads

Raw links open the publisher’s original files. Save them under the names shown here to rebuild the cleaned files.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-coal-mines-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coal-mines-2027-01/cleaned-coal-mines-index.csv) | 459 | CSV | 50 KB |
| [cleaned-coal-mines.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coal-mines-2027-01/cleaned-coal-mines.gpkg.zip) | 451 | GeoPackage · ZIP | 33 KB |
| [cleaned-coal-mines.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-coal-mines-2027-01/cleaned-coal-mines.parquet) | 451 | GeoParquet | 30 KB |
| [raw-coal-mines.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/mining/Indian_Coal_Mines_dataset.parquet) | 459 | GeoParquet | 57 KB |

## Reading the data

One mine record per source serial number.

Join on mine_no. The reported_mt column preserves the original production figures labelled MT. Their sum differs from national statistics. Use the figures only to trace the original records. Coordinates marked approximate may represent nearby landmarks.

## Checks

The source marks 324 locations exact and 135 approximate. Five points disagree with their reported state, two lie outside the outline and one lacks a unique district match. All eight stay in the index without coordinates. Two named mines share the same approximate point.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw files in the source folder. Download the district and state files listed in [metadata.json](metadata.json) to the same folder. Run the [build script](../../../scripts/release_layers/coal_mines.py) from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/coal_mines.py source output
```

## Sources

- [Mining](https://github.com/ramSeraph/indian_land_features/releases/tag/mining) · S. Pai, H. Zerriffi and S. Kaluarachchi, Harvard Dataverse via Indian Open Maps
- [Indian coal mine location and production, December 2020](https://doi.org/10.7910/DVN/TDEK8O) · S. Pai, H. Zerriffi and S. Kaluarachchi
- [Provisional Coal Statistics 2019-20](https://www.coalcontroller.gov.in/files/provisional_coal_statistics_document/provisionalcoalstatistics2019_20.pdf) · Coal Controller’s Organisation
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts) · Local Government Directory and Indian Open Maps
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates) · Survey of India
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) · Survey of India and DataMeet

S. Pai, H. Zerriffi and S. Kaluarachchi, Harvard Dataverse via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.
