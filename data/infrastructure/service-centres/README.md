# Common Service Centres and Aadhaar Locations

Separate maps of 389,222 Common Service Centres and 78,095 Aadhaar directory entries. The two services can share a location.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/infrastructure-service-centres/)

## Downloads

Raw links open the original files on Indian Open Maps’ GitHub releases. The file raw-sources.csv lists their URLs, sizes and SHA-256 checksums. Cleaned files are on this release.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-aadhaar-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-service-centres-2027-01/cleaned-aadhaar-index.csv) | 79,023 | CSV | 7.5 MB |
| [cleaned-aadhaar.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-service-centres-2027-01/cleaned-aadhaar.gpkg.zip) | 78,095 | GeoPackage · ZIP | 3.6 MB |
| [cleaned-aadhaar.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-service-centres-2027-01/cleaned-aadhaar.parquet) | 78,095 | GeoParquet | 1.9 MB |
| [cleaned-common-service-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-service-centres-2027-01/cleaned-common-service-index.csv) | 401,268 | CSV | 38.7 MB |
| [cleaned-common-service.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-service-centres-2027-01/cleaned-common-service.gpkg.zip) | 389,222 | GeoPackage · ZIP | 17.7 MB |
| [cleaned-common-service.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-service-centres-2027-01/cleaned-common-service.parquet) | 389,222 | GeoParquet | 7.9 MB |
| [raw-aadhaar.parquet](https://github.com/ramSeraph/indian_facilities/releases/download/govt-services/Bharatmaps_Grammanchitra_Aadhar_Centers.parquet) | 79,023 | GeoParquet | 8.5 MB |
| [raw-common-service.parquet](https://github.com/ramSeraph/indian_facilities/releases/download/govt-services/Bharatmaps_MeitY_CSCs_2022.parquet) | 401,268 | GeoParquet | 35.4 MB |
| [raw-sources.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-service-centres-2027-01/raw-sources.csv) | 2 | CSV | 568 bytes |

## Reading the data

One source entry per index row. Each map shows distinct positions within one directory.

Join the CSC map to its index on centre_id and source_row. Use record_id within the Aadhaar directory. Device is the source equipment code. The maps omit operator names, street addresses and contact details. The lists cover different dates.

## Checks

Two repeated CSC records were removed from the map. The index retains them along with 11,195 records whose district code differs from the geographic match. Both maps exclude shared coordinates, state conflicts and uncertain locations. Blank map fields indicate a withheld match.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Use the [publisher download script](../../../scripts/release_layers/publisher.py) with raw-sources.csv to save and verify the listed files.

```sh
python scripts/release_layers/publisher.py raw-sources.csv source
```

Place [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [cleaned-SOI_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) in the source folder. From the repository root, run the [build script](../../../scripts/release_layers/service_centres.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/service_centres.py source output
```

## Sources

- [Common Service Centres and Aadhaar Locations source files](https://github.com/ramSeraph/indian_facilities/releases/tag/govt-services)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [State boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fstates)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

BharatMaps, MeitY and Gram Manchitra via Indian Open Maps. Credit to the DataMeet community. Boundary checks use LGD and Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
