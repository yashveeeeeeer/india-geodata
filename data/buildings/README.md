# Buildings Data

Building footprints and annual estimates of building count, footprint area and volume for India.

## Sub-datasets

| Directory | Description | Source | License |
|-----------|-------------|--------|---------|
| [urban/](urban/) | Urban building footprints across states/UTs (84 downloads, 9.0 GiB) | AMRUT, Bhuvan, GSDL Delhi, VEDAS, NESDR via ramSeraph | CC0 1.0 |
| [google/](google/) | Google Open Buildings India 2023 (47 assets, 66.3 GiB) | Google Research Open Buildings V3 via ramSeraph | CC-BY-4.0 |
| [microsoft/](microsoft/) | Microsoft Buildings India (11 assets, 12.3 GiB) | Microsoft GlobalMLBuildingFootprints via ramSeraph | ODbL |
| [temporal/](temporal/) | Annual estimates for districts, Assembly and Parliamentary constituencies, 2016–2023 | WorldPop, Google Open Buildings Temporal, DataMeet and Susewind | Per file, Assembly non-commercial |

## Formats

Footprint polygons are available as Parquet and PMTiles from [ramSeraph/indian_buildings](https://github.com/ramSeraph/indian_buildings) releases. Microsoft and the urban footprints also come as GeoJSONL (.7z). Microsoft's archive is split into parts (`.7z.001`, `.7z.002`, ...).

The [annual estimates](https://yashveeeeeeer.github.io/india-geodata/building-change/) are CSV files in this project's GitHub releases. The district explorer also links to the original WorldPop GeoTIFFs.

## Sources

- **ramSeraph/indian_buildings** -- https://github.com/ramSeraph/indian_buildings
- **Google Research Open Buildings** -- https://sites.research.google/open-buildings/
- **Microsoft GlobalMLBuildingFootprints** -- https://github.com/microsoft/GlobalMLBuildingFootprints
- **AMRUT / Bhuvan / GSDL Delhi / VEDAS / NESDR** -- Government and institutional urban building data

## License

See individual sub-dataset READMEs for licensing details.
