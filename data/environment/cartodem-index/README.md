# CartoDEM Elevation Tile Index

Find 373 CartoDEM tiles by grid code or footprint. Each entry links to the original file and an elevation raster adjusted to EGM2008.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/env-cartodem-index/)

## Downloads

Raw links open the original files on Indian Open Maps’ GitHub releases. The file raw-sources.csv lists their URLs, sizes and SHA-256 checksums. Cleaned files are on this release.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-cartodem-lookup.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-cartodem-index-2027-01/cleaned-cartodem-lookup.csv) | 373 | CSV | 103 KB |
| [cleaned-cartodem.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-cartodem-index-2027-01/cleaned-cartodem.gpkg.zip) | 373 | GeoPackage · ZIP | 23 KB |
| [cleaned-cartodem.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-cartodem-index-2027-01/cleaned-cartodem.parquet) | 373 | GeoParquet | 19 KB |
| [raw-cartodem.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/cartodem-30m-v3r1/Bhuvan_CartoDEM_v3r1_EGM2008.stac.parquet) | 543 | GeoParquet | 47 KB |
| [raw-grid.parquet](https://github.com/ramSeraph/indian_land_features/releases/download/cartodem-30m-v3r1-orig/Bhuvan_CartoDEM_v3r1_grid.parquet) | 543 | GeoParquet | 15 KB |
| [raw-sources.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-cartodem-index-2027-01/raw-sources.csv) | 2 | CSV | 561 bytes |

## Reading the data

One footprint per elevation tile. The lookup gives the west, south, east and north bounds in degrees.

The footprints follow the adjusted raster edges. These are half a pixel west and north of the nominal grid. Each raster has 3,600 rows and columns at one arc-second spacing. Coverage can include masked cells or extend beyond the national boundary.

## Checks

All 543 grid references matched a raster. The two sets of footprints select the same 373 tiles against the reference outline. The other 170 remain in the raw indexes. The adjusted rasters use Copernicus GLO-30 masks. Their river elevations are experimental.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Use the [publisher download script](../../../scripts/release_layers/publisher.py) with raw-sources.csv to save and verify the listed files.

```sh
python scripts/release_layers/publisher.py raw-sources.csv source
```

From the repository root, run the [build script](../../../scripts/release_layers/cartodem_index.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/cartodem_index.py source output
```

## Sources

- [CartoDEM Elevation Tile Index source files](https://github.com/ramSeraph/indian_land_features/releases/tag/cartodem-30m-v3r1)
- [Bhuvan CartoDEM 30m v3r1 Grid](https://github.com/ramSeraph/indian_land_features/releases/tag/cartodem-30m-v3r1-orig)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

ISRO and NRSC through Bhuvan. Adjusted tiles and index by Indian Open Maps using Copernicus GLO-30 masks. Credit to the DataMeet community. Outline check uses Survey of India. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
