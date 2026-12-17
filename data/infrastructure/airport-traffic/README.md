# Airport Passenger Traffic and Aircraft Movements

Annual passenger and aircraft movements at 145 airports. In 2025-26 these airports reported 420,089,356 passenger movements and 2,906,241 aircraft movements.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/infrastructure-airport-traffic/)

## Downloads

Raw links open the original files on the publisher's website. The file raw-sources.csv lists their URLs, sizes and SHA-256 checksums. Cleaned downloads are on GitHub. The raw worldwide airport directory is also on GitHub.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-airport-traffic.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-airport-traffic-2026-12/cleaned-airport-traffic.csv) | 290 | CSV | 11 KB |
| [cleaned-airports.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-airport-traffic-2026-12/cleaned-airports.gpkg.zip) | 145 | GeoPackage · ZIP | 16 KB |
| [cleaned-airports.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-airport-traffic-2026-12/cleaned-airports.parquet) | 145 | GeoParquet | 24 KB |
| [cleaned-passenger-revisions-2024-25.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-airport-traffic-2026-12/cleaned-passenger-revisions-2024-25.csv) | 146 | CSV | 4 KB |
| [raw-airports.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-airport-traffic-2026-12/raw-airports.csv) | 86,581 | CSV | 12.2 MB |
| [raw-movements-2026.pdf](https://www.aai.aero/sites/default/files/traffic-news/Mar2k26Annex2_0.pdf) | Multiple tables | PDF | 478 KB |
| [raw-passengers-2025.pdf](https://www.aai.aero/sites/default/files/traffic-news/Mar2k25Annex3_0.pdf) | Multiple tables | PDF | 379 KB |
| [raw-passengers-2026.pdf](https://www.aai.aero/sites/default/files/traffic-news/Mar2k26Annex3_0.pdf) | Multiple tables | PDF | 480 KB |
| [raw-sources.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-airport-traffic-2026-12/raw-sources.csv) | 3 | CSV | 659 B |

## Reading the data

Join the map and annual table on ident, the OurAirports identifier. Keep the AAI reporting label for comparison with the annual tables. Each row combines domestic and international traffic. Passenger counts include arrivals and departures. The year in a map column is the starting year of the financial year.

Both years use the April to March columns of the March 2026 reports. The revision table compares the 2024-25 passenger figures in two releases. A blank means the label was absent from that release. The raw airport directory covers the world.

## Checks

The 145 labels match across Annexures II C and III C. Their totals agree with both years in the March 2026 reports. The March 2025 airport rows exceed that report's printed passenger total by 15,905. The later edition reduces Goa by 15,905 and increases Hyderabad by 317,164. Dabolim and Mopa, Mumbai and Navi Mumbai, and the two Kanpur airports have separate identifiers. Agatti retains its point with blank LGD codes because the district polygon did not give a unique match.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Run the [publisher download script](../../../scripts/release_layers/publisher.py) with raw-sources.csv from this release. It checks each original against the recorded size and checksum.

```sh
python scripts/release_layers/publisher.py raw-sources.csv source
```

Also place raw-airports.csv and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in the same folder. From the repository root, run the [build script](../../../scripts/release_layers/airtraffic.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio. The PDF tables use PyMuPDF.

```sh
python scripts/release_layers/airtraffic.py source output
```

## Sources

- [Passenger traffic, March 2026](https://www.aai.aero/sites/default/files/traffic-news/Mar2k26Annex3_0.pdf)
- [Aircraft movements, March 2026](https://www.aai.aero/sites/default/files/traffic-news/Mar2k26Annex2_0.pdf)
- [Passenger traffic, March 2025](https://www.aai.aero/sites/default/files/traffic-news/Mar2k25Annex3_0.pdf)
- [Airport identifiers and coordinates](https://ourairports.com/data/)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

Traffic figures from Airports Authority of India. The reports link to AAI. Airport locations and identifiers from OurAirports are in the public domain. Boundary checks use LGD, Indian Open Maps, Survey of India and DataMeet.

[Reuse terms](https://aai.aero/en/disclaimer)
