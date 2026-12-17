# Microsoft Buildings India

Building footprint polygons for India from Microsoft GlobalMLBuildingFootprints. ML-detected footprints from satellite imagery.

## Contents

| Item | Details |
|------|---------|
| **Assets** | 11 files |
| **Total size** | 12.3 GiB |
| **Formats** | GeoJSONL (.7z), Parquet, PMTiles |

[Download from India GeoData](https://github.com/yashveeeeeeer/india-geodata/releases/tag/buildings/microsoft)

## Coverage by format

The four GeoParquet files contain 43,409,882 rows. Their easternmost coordinate is 77.9701°E, so combining them still leaves out eastern locations. Use `ms_buildings_india.parquet.meta.json` to check each file's extent.

The GeoJSONL archive contains 86,783,030 lines and includes footprints east of 78°E. Save all three volumes in the same folder and open `ms_buildings_india.geojsonl.7z.001` with 7-Zip. Allow 31.7 GB for the extracted file.

For map display, use the two PMTiles files with `ms_buildings_india.mosaic.json`.

## Source

- **Release:** [ramSeraph/indian_buildings -- MSBI](https://github.com/ramSeraph/indian_buildings/releases/tag/MSBI)
- **Upstream:** [Microsoft GlobalMLBuildingFootprints](https://github.com/microsoft/GlobalMLBuildingFootprints)

## License

[ODbL](https://opendatacommons.org/licenses/odbl/) -- Open Database License

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/buildings-microsoft/)
