# Urban Buildings India

Building footprint polygons for urban areas across Indian states and UTs. Aggregated from AMRUT/Bhuvan, GSDL Delhi, VEDAS, NESDR, and other sources.

## Contents

| Item | Details |
|------|---------|
| **Assets** | 84 downloads in 28 collections |
| **Total size** | 9.0 GiB |
| **Formats** | GeoJSONL (.7z), Parquet, PMTiles |

[Download from India GeoData](https://github.com/yashveeeeeeer/india-geodata/releases/tag/buildings/urban)

Choose a location and format. File names are case-sensitive.

Two downloads were restored from the upstream release on 14 December 2026. Files ending in `.damaged` are retained for comparison only.

- Punjab (`PB_AMRUT_Buildings.parquet`) has 2,375,933 readable rows. The previous file had two unreadable row groups.
- Uttar Pradesh (`UP_AMRUT_Buildings.geojsonl.7z`) contains 10,400,043 features. The previous archive failed to extract. The restored archive passes its CRC check and matches the Parquet row count.

## Source

- **Release:** [ramSeraph/indian_buildings -- urban](https://github.com/ramSeraph/indian_buildings/releases/tag/urban)
- **Upstream:** AMRUT, Bhuvan, GSDL Delhi, VEDAS, NESDR

## License

[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) -- Public Domain

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/buildings-urban/)
