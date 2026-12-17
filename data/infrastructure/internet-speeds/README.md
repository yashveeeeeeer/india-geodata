# Mobile and Fixed Internet Speeds

Download speed, upload speed, latency and test counts for 442,831 mobile tiles and 292,870 fixed tiles in India. District medians are available separately.

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records. The raw files cover the world and the cleaned files cover India.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-district-speeds-2026-q3.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-internet-speeds-2026-12/cleaned-district-speeds-2026-q3.csv) | 1,566 | CSV | 104 KB |
| [cleaned-fixed-india-2026-q3.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-internet-speeds-2026-12/cleaned-fixed-india-2026-q3.gpkg.zip) | 292,870 | GeoPackage · ZIP | 17.5 MB |
| [cleaned-fixed-india-2026-q3.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-internet-speeds-2026-12/cleaned-fixed-india-2026-q3.parquet) | 292,870 | GeoParquet | 8.7 MB |
| [cleaned-mobile-india-2026-q3.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-internet-speeds-2026-12/cleaned-mobile-india-2026-q3.gpkg.zip) | 442,831 | GeoPackage · ZIP | 26.6 MB |
| [cleaned-mobile-india-2026-q3.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-internet-speeds-2026-12/cleaned-mobile-india-2026-q3.parquet) | 442,831 | GeoParquet | 13.1 MB |
| [raw-fixed-world-2026-q3.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-internet-speeds-2026-12/raw-fixed-world-2026-q3.parquet) | 6,640,362 | Parquet | 348.2 MB |
| [raw-mobile-world-2026-q3.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-internet-speeds-2026-12/raw-mobile-world-2026-q3.parquet) | 3,477,926 | Parquet | 180.9 MB |

## Reading the data

The raw files cover the world. The cleaned files keep tiles with centres inside the Survey of India outline. The original tile edges are intact. Speeds in the tile files are in kbps and latency is in milliseconds.

The district table gives each tested tile equal weight. It reports the median of the tile averages in Mbps and milliseconds where at least 25 tiles have a unique district match. Counts below 25 remain visible. The tests describe measured connections. They cannot establish network availability or household coverage.

## Checks

All tile keys are unique within each connection type. Districts matched 441,269 mobile and 291,362 fixed tiles. The other tiles have blank district codes. The minimum sample leaves 737 mobile and 713 fixed district medians.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw downloads and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/speedtest.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/speedtest.py source output
```

## Sources

- [Speedtest open data](https://registry.opendata.aws/speedtest-global-performance/)
- [Tile attributes](https://github.com/teamookla/ookla-open-data)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)

## Terms

Speedtest® by Ookla® Global Fixed and Mobile Network Performance Maps, Q3 2026, accessed on 17 December 2026 via AWS. India Geodata selected Indian tiles and calculated district medians. CC BY-NC-SA 4.0. Boundary credits include Survey of India, DataMeet, LGD and Indian Open Maps.

[Reuse terms](https://creativecommons.org/licenses/by-nc-sa/4.0/)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/infrastructure-internet-speeds/)
