# Digital Banking Units

Locations and opening dates for 111 digital banking units operated by 27 banks in the RBI directory.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-digital-banking/)

## Downloads

Files starting with raw- are unchanged source downloads. Files starting with cleaned- contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-digital-banking-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-digital-banking-2027-01/cleaned-digital-banking-index.csv) | 111 | CSV | 20 KB |
| [cleaned-digital-banking.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-digital-banking-2027-01/cleaned-digital-banking.gpkg.zip) | 111 | GeoPackage · ZIP | 15 KB |
| [cleaned-digital-banking.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-digital-banking-2027-01/cleaned-digital-banking.parquet) | 111 | GeoParquet | 23 KB |
| [raw-digital-banking.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-digital-banking-2027-01/raw-digital-banking.parquet) | 111 | GeoParquet | 25 KB |

## Reading the data

One digital banking unit per RBI part 1 code.

The map and index use the same unit code. The RBI population group describes the centre. The mapped district comes from the point and can differ from the district recorded by the bank. The directory is a snapshot and cannot establish current operating status.

## Checks

All 111 codes and locations are distinct. Opening dates come from actualOpenDate, recorded in milliseconds. Converting to Indian time before taking the calendar date preserves midnight openings. The file contains 82 openings in 2022, 11 in 2023, 12 in 2024 and six in 2025.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw GeoParquet downloads, [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/digital_banking.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/digital_banking.py source output
```

## Sources

- [RBI Banks Digital Banking Units](https://github.com/ramSeraph/indian_facilities/releases/tag/banking)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

Reserve Bank of India via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
