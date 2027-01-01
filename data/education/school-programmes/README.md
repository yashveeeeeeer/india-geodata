# Atal Tinkering Labs and Tribal Welfare Schools

Three school maps cover 3,004 Atal Tinkering Lab sites, 95 Eklavya model residential schools and 37,122 schools in the Tribal Welfare Department list.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/education-school-programmes/)

## Downloads

Files starting with raw- are unchanged source downloads. Files starting with cleaned- contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-eklavya-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-programmes-2027-01/cleaned-eklavya-index.csv) | 95 | CSV | 18 KB |
| [cleaned-eklavya.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-programmes-2027-01/cleaned-eklavya.gpkg.zip) | 95 | GeoPackage · ZIP | 13 KB |
| [cleaned-eklavya.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-programmes-2027-01/cleaned-eklavya.parquet) | 95 | GeoParquet | 20 KB |
| [cleaned-tinkering-labs-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-programmes-2027-01/cleaned-tinkering-labs-index.csv) | 3,074 | CSV | 458 KB |
| [cleaned-tinkering-labs.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-programmes-2027-01/cleaned-tinkering-labs.gpkg.zip) | 3,004 | GeoPackage · ZIP | 226 KB |
| [cleaned-tinkering-labs.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-programmes-2027-01/cleaned-tinkering-labs.parquet) | 3,004 | GeoParquet | 147 KB |
| [cleaned-tribal-welfare-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-programmes-2027-01/cleaned-tribal-welfare-index.csv) | 38,171 | CSV | 5.5 MB |
| [cleaned-tribal-welfare.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-programmes-2027-01/cleaned-tribal-welfare.gpkg.zip) | 37,122 | GeoPackage · ZIP | 2.1 MB |
| [cleaned-tribal-welfare.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-programmes-2027-01/cleaned-tribal-welfare.parquet) | 37,122 | GeoParquet | 1.2 MB |
| [raw-eklavya.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-programmes-2027-01/raw-eklavya.parquet) | 95 | GeoParquet | 14 KB |
| [raw-tinkering-labs.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-programmes-2027-01/raw-tinkering-labs.parquet) | 3,074 | GeoParquet | 261 KB |
| [raw-tribal-welfare.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-school-programmes-2027-01/raw-tribal-welfare.parquet) | 38,171 | GeoParquet | 2.4 MB |

## Reading the data

One school code per mapped record within each list. Each index keeps all source rows.

Use school_code within each list. Preserve leading zeros. The three lists overlap and do not measure current programme participation. Source_row gives the position in the original file, starting at one. The index records why a location was withheld. State and district codes describe the mapped point.

## Checks

The lab list contains 21 repeated rows and eight codes with conflicting locations. The maps exclude shared points, ambiguous districts and state mismatches. Nineteen tribal welfare records have coordinates that disagree with their geometry. All remain in the index without mapped coordinates.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw GeoParquet downloads, [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/school_programmes.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/school_programmes.py source output
```

## Sources

- [Atal Tinkering Labs and Tribal Welfare Schools source files](https://github.com/ramSeraph/indian_facilities/releases/tag/education)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

BharatMaps via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
