# Health Facilities, Hospitals and Blood Banks

Historical maps of 134,069 health facilities, 4,501 hospital directory entries and 877 blood bank records. The facility and hospital lists overlap.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/healthcare-health-directories/)

## Downloads

Raw links open the original files on Indian Open Maps’ GitHub releases. The file raw-sources.csv lists their URLs, sizes and SHA-256 checksums. Cleaned files are on this release.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-blood-banks-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-health-directories-2027-01/cleaned-blood-banks-index.csv) | 897 | CSV | 100 KB |
| [cleaned-blood-banks.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-health-directories-2027-01/cleaned-blood-banks.gpkg.zip) | 877 | GeoPackage · ZIP | 65 KB |
| [cleaned-blood-banks.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-health-directories-2027-01/cleaned-blood-banks.parquet) | 877 | GeoParquet | 51 KB |
| [cleaned-nhp-hospitals-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-health-directories-2027-01/cleaned-nhp-hospitals-index.csv) | 10,843 | CSV | 991 KB |
| [cleaned-nhp-hospitals.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-health-directories-2027-01/cleaned-nhp-hospitals.gpkg.zip) | 4,501 | GeoPackage · ZIP | 280 KB |
| [cleaned-nhp-hospitals.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-health-directories-2027-01/cleaned-nhp-hospitals.parquet) | 4,501 | GeoParquet | 173 KB |
| [cleaned-nin-facilities-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-health-directories-2027-01/cleaned-nin-facilities-index.csv) | 166,462 | CSV | 16.8 MB |
| [cleaned-nin-facilities.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-health-directories-2027-01/cleaned-nin-facilities.gpkg.zip) | 134,069 | GeoPackage · ZIP | 7.2 MB |
| [cleaned-nin-facilities.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-health-directories-2027-01/cleaned-nin-facilities.parquet) | 134,069 | GeoParquet | 3.9 MB |
| [raw-blood-banks.parquet](https://github.com/ramSeraph/indian_facilities/releases/download/health/Datagov_NHP_Blood_Banks_2015.parquet) | 897 | GeoParquet | 93 KB |
| [raw-nhp-hospitals.parquet](https://github.com/ramSeraph/indian_facilities/releases/download/health/NHP_Hospital_Directory_2025.parquet) | 10,843 | GeoParquet | 841 KB |
| [raw-nin-facilities.parquet](https://github.com/ramSeraph/indian_facilities/releases/download/health/Datagov_NIN_Health_Facilties_2025.parquet) | 166,462 | GeoParquet | 11.5 MB |
| [raw-sources.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-health-directories-2027-01/raw-sources.csv) | 3 | CSV | 795 bytes |

## Reading the data

One directory entry per serial within each file.

Read serial as text within one register. Each index retains every row from the corresponding spatial file. The hospital and blood bank extracts cover only records with coordinates in the source archive. Neither is a complete national list. The maps omit phone numbers and addresses.

## Checks

Records sharing coordinates stay in the index without map positions. Other exclusions include missing names and boundary conflicts. Unknown categories marked 0 or NA are blank. Two 2015 entries under Jammu and Kashmir now fall in Ladakh. Both keep the original state label alongside the geographic state. The cleaned files leave 25 missing blood bank districts blank. The facility index also leaves one missing district and one missing facility name blank.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Use the [publisher download script](../../../scripts/release_layers/publisher.py) with raw-sources.csv to save and verify the listed files.

```sh
python scripts/release_layers/publisher.py raw-sources.csv source
```

Place [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/health_directories.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/health_directories.py source output
```

## Sources

- [Health Facilities, Hospitals and Blood Banks source files](https://github.com/ramSeraph/indian_facilities/releases/tag/health)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

National Health Portal via data.gov.in and Indian Open Maps. Government Open Data License - India. Credit to the DataMeet community. Boundary checks use LGD and Survey of India.

[Reuse terms](https://www.data.gov.in/Godl)
