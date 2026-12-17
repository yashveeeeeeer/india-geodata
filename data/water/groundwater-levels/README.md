# Groundwater Levels

Groundwater depth in metres below ground level at 66,209 India-WRIS stations. A separate table covers 5,352 Atal Bhujal well records before and after the monsoon from 2015 to 2022.

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-atal-checks.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-levels-2026-12/cleaned-atal-checks.csv) | 5,490 | CSV | 97 KB |
| [cleaned-atal-levels.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-levels-2026-12/cleaned-atal-levels.csv) | 85,632 | CSV | 2.2 MB |
| [cleaned-atal-wells.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-levels-2026-12/cleaned-atal-wells.gpkg.zip) | 5,352 | GeoPackage · ZIP | 320 KB |
| [cleaned-atal-wells.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-levels-2026-12/cleaned-atal-wells.parquet) | 5,352 | GeoParquet | 207 KB |
| [cleaned-wris-checks.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-levels-2026-12/cleaned-wris-checks.csv) | 92,973 | CSV | 2.2 MB |
| [cleaned-wris-stations.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-levels-2026-12/cleaned-wris-stations.gpkg.zip) | 66,209 | GeoPackage · ZIP | 4.3 MB |
| [cleaned-wris-stations.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-levels-2026-12/cleaned-wris-stations.parquet) | 66,209 | GeoParquet | 2.4 MB |
| [raw-atal-bhujal.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-levels-2026-12/raw-atal-bhujal.parquet) | 5,490 | GeoParquet | 430 KB |
| [raw-wris.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-groundwater-levels-2026-12/raw-wris.parquet) | 92,973 | GeoParquet | 5.9 MB |

## Reading the data

India-WRIS gives the latest available readings at each station. Use station_code. The paired field identifies 21,874 stations with both seasonal readings from the same year. Years vary by station. A greater depth means water was farther below ground.

Join the Atal Bhujal wells to the seasonal CSV on source_row. Each row in the CSV identifies a source record, year and season. Of 85,632 possible observations, 54,467 have a depth. Dry wells and missing readings have separate status values. The two networks may overlap.

## Checks

The WRIS checks file accounts for all 92,973 stations. We set aside 25,867 without readings, 821 with unresolved locations or state conflicts and 76 without a usable depth. We left negative depths, values above 300 m and the source values 999 and -999 blank for review. The 300 m threshold is a screening choice. Values remain in the raw file. District codes use station coordinates. Several stations can share coordinates.

Of 5,490 Atal Bhujal records, one repeated another record in every field except serial number, four had conflicting histories at the same ID and coordinates and 133 disagreed with their mapped state or district. The checks file gives the status of each row. We left 119 readings deeper than the reported well depth and four negative readings blank. The source uses NA for 435 well identifiers. We keep their serial numbers. Six mapped rows have no usable numeric depths.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw downloads and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/groundwater.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/groundwater.py source output
```

## Sources

- [India-WRIS station summaries](https://bharatlas.com/view/wris_groundwater_levels)
- [Atal Bhujal monitoring wells](https://bharatlas.com/view/atal_bhujal_wells)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

India-WRIS station summaries via bharatlas follow the source terms. Atal Bhujal data from data.gov.in via bharatlas, GODL-India. Boundaries from LGD, Indian Open Maps, Survey of India and DataMeet.

[Reuse terms](https://cwc.gov.in/sites/default/files/hddp2013.pdf)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/water-groundwater-levels/)
