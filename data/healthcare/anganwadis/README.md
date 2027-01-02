# Anganwadi Centres

The map shows 755,880 named Anganwadi centres with a distinct source code and a checked location. Coverage differs by state.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/healthcare-anganwadis/)

## Downloads

Raw links open the publisher’s original files. Save them under the names shown here to rebuild the cleaned files.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-anganwadis-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-anganwadis-2027-01/cleaned-anganwadis-index.csv) | 1,224,038 | CSV | 165.3 MB |
| [cleaned-anganwadis.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-anganwadis-2027-01/cleaned-anganwadis.gpkg.zip) | 755,880 | GeoPackage · ZIP | 43.0 MB |
| [cleaned-anganwadis.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-anganwadis-2027-01/cleaned-anganwadis.parquet) | 755,880 | GeoParquet | 20.3 MB |
| [raw-anganwadis.parquet](https://github.com/ramSeraph/indian_facilities/releases/download/health/GatiShakti_ICDS_Anganvadis.parquet) | 1,224,038 | GeoParquet | 80.9 MB |

## Reading the data

One named centre record per retained source code.

Join on source_row. Treat source_code as the publisher’s text. Decimal formatting prevents reliable joins to external centre registers. A shared point does not establish a shared building.

## Checks

Of 1,224,038 records, 462,464 lack a usable centre name after location checks and 3,297 have no usable code. Two more share a code. Another 2,395 fail location or state checks. The index records the first reason for each exclusion. No national total can be inferred.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw files in the source folder. Download the district and state files listed in [metadata.json](metadata.json) to the same folder. Run the [build script](../../../scripts/release_layers/anganwadis.py) from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/anganwadis.py source output
```

## Sources

- [Health](https://github.com/ramSeraph/indian_facilities/releases/tag/health) · Ministry of Women and Child Development via PM GatiShakti via Indian Open Maps
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts) · Local Government Directory and Indian Open Maps
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates) · Survey of India
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) · Survey of India and DataMeet

Ministry of Women and Child Development via PM GatiShakti via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.
