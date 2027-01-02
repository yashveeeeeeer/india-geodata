# Mineral Exploration Boreholes

The map locates 6,898 drilling records. The index retains 6,904 records, including 4,189 with a reported length in metres.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/env-boreholes/)

## Downloads

Raw links open the publisher’s original files. Save them under the names shown here to rebuild the cleaned files.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-boreholes-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-boreholes-2027-01/cleaned-boreholes-index.csv) | 6,904 | CSV | 964 KB |
| [cleaned-boreholes.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-boreholes-2027-01/cleaned-boreholes.gpkg.zip) | 6,898 | GeoPackage · ZIP | 399 KB |
| [cleaned-boreholes.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-boreholes-2027-01/cleaned-boreholes.parquet) | 6,898 | GeoParquet | 257 KB |
| [raw-boreholes.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/mining/NGDR_Mining_Exploration_Drilling_Boreholes.parquet) | 6,904 | GeoParquet | 565 KB |

## Reading the data

One NGDR drilling record per record_id. Different records can share a coordinate.

Join the map to the index on source_row. Use record_id when borehole_id is missing. District names and codes refer to the boundary files used for the location check.

## Checks

Five points fall outside the outline and one has no unique district match. The index flags 46 records at shared coordinates. Seven records have malformed, future or reversed dates. Uncertain dates are blank. All coordinates agree with the source decimal degrees.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw files in the source folder. Download the district and state files listed in [metadata.json](metadata.json) to the same folder. Run the [build script](../../../scripts/release_layers/boreholes.py) from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/boreholes.py source output
```

## Sources

- [Mining](https://github.com/ramSeraph/indian_land_features/releases/tag/mining) · National Geoscience Data Repository via Indian Open Maps
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts) · Local Government Directory and Indian Open Maps
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates) · Survey of India
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) · Survey of India and DataMeet

National Geoscience Data Repository via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.
