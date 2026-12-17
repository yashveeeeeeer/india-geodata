# Block Boundaries

Block-level administrative boundaries of India.

## Files

All files are distributed via GitHub Releases under the tag **`admin/blocks`**.

| File | Source | Format |
|------|--------|--------|
| `LGD_Blocks.parquet` | Local Government Directory | Parquet |
| `LGD_Blocks.pmtiles` | Local Government Directory | PMTiles |
| `LGD_Blocks.geojsonl.7z` | Local Government Directory | GeoJSONL (7z) |
| `PMGSY_Blocks.parquet` | PMGSY (Pradhan Mantri Gram Sadak Yojana) | Parquet |
| `PMGSY_Blocks.pmtiles` | PMGSY (Pradhan Mantri Gram Sadak Yojana) | PMTiles |
| `PMGSY_Blocks.geojsonl.7z` | PMGSY (Pradhan Mantri Gram Sadak Yojana) | GeoJSONL (7z) |
| `bhuvan_blocks.parquet` | Bhuvan (ISRO) | Parquet |
| `bhuvan_blocks.pmtiles` | Bhuvan (ISRO) | PMTiles |
| `bhuvan_blocks.geojsonl.7z` | Bhuvan (ISRO) | GeoJSONL (7z) |

### Cleaned GeoParquet

| Source layer | Rows | Repaired | Original | Cleaned |
| --- | ---: | ---: | --- | --- |
| LGD Blocks | 7,146 | 152 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/LGD_Blocks.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/LGD_Blocks.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/cleaned-LGD_Blocks.parquet) |
| Bhuvan blocks | 6,393 | 43 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/bhuvan_blocks.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/bhuvan_blocks.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/cleaned-bhuvan_blocks.parquet) |
| PMGSY Blocks | 6,637 | 2 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/PMGSY_Blocks.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/PMGSY_Blocks.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/cleaned-PMGSY_Blocks.parquet) |

These layers retain all source records. In Bhuvan 75 rows share footprints in 29 groups. In PMGSY 49 rows share footprints in 15 groups. Do not count a repeated footprint as a unique block or add overlapping areas.

Use one version per layer. The cleaned GeoParquets preserve every record and repair polygon rings only. The PMTiles and archives still contain the original editions. See the [checks, row numbers and rebuild instructions](../geometry-checks/).

### Download

The command below retrieves the whole release, including both versions. Use the table above for individual files.

```bash
gh release download admin/blocks -R yashveeeeeeer/india-geodata
```

## Sources

| Source | Description |
|--------|-------------|
| LGD | Local Government Directory, Ministry of Panchayati Raj |
| PMGSY | Pradhan Mantri Gram Sadak Yojana |
| Bhuvan | ISRO Bhuvan geoportal |

## Coordinate Reference System

WGS 84 (EPSG:4326)

## License

CC0 (Public Domain)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/admin-blocks/)
