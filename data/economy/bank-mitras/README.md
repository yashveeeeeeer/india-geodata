# Bank Mitras by District, 2022

The map counts 1,568,459 banking correspondent records at 1,413,489 distinct positions in 751 districts. The public-field extract contains only the two geography codes supplied for each record.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-bank-mitras/)

## Downloads

The raw CSV is a public-field extract with two geography codes. The full source is excluded because it contains personal details and precise locations.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-bank-mitras-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bank-mitras-2027-01/cleaned-bank-mitras-index.csv) | 759 | CSV | 17 KB |
| [cleaned-bank-mitras.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bank-mitras-2027-01/cleaned-bank-mitras.gpkg.zip) | 751 | GeoPackage · ZIP | 35.7 MB |
| [cleaned-bank-mitras.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bank-mitras-2027-01/cleaned-bank-mitras.parquet) | 751 | GeoParquet | 42.2 MB |
| [raw-bank-mitras-public-fields.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-bank-mitras-2027-01/raw-bank-mitras-public-fields.csv) | 1,629,663 | CSV | 10.8 MB |

## Reading the data

One district with checked locations. Records, unique positions and individual agents are different measures.

Use state_lgd and dist_lgd together. Read stcode11 and dtcode11 in the public extract as reported strings. They do not establish a Census boundary edition. Districts without checked positions have no mapped value.

## Checks

Of 1,629,663 records, 61,204 fail coordinate, state or boundary checks. The index counts exclusions by reason. The public extract omits personal data and exact locations. Its rows are sorted by the two codes. District counts cannot be reconstructed from those codes alone.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

The [build script](../../../scripts/release_layers/bank_mitras.py) requires authorised access to the full 2022 DFS Bank Mitras source. Keep that input private as raw-bank-mitras.parquet in the source folder. Publish only the four files in the output folder. Download the district and state files listed in [metadata.json](metadata.json) to the same folder. Run the script from the repository root with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/bank_mitras.py source output
```

## Sources

- [Department of Financial Services](https://financialservices.gov.in/) · Ministry of Finance
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts) · Local Government Directory and Indian Open Maps
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates) · Survey of India
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country) · Survey of India and DataMeet

Department of Financial Services via BharatMaps via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.
