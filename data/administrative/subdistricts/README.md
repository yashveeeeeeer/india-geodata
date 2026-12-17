# Subdistrict Boundaries

[Compare editions, download files and cite this dataset](https://yashveeeeeeer.github.io/india-geodata/datasets/admin-subdistricts/)

Subdistrict-level (Tehsil / Taluk / Mandal) administrative boundaries of India.

## Files

All files are distributed via GitHub Releases under the tag **`admin/subdistricts`**.

| File | Source | Format |
|------|--------|--------|
| `LGD_Subdistricts.parquet` | Local Government Directory | Parquet |
| `LGD_Subdistricts.pmtiles` | Local Government Directory | PMTiles |
| `LGD_Subdistricts.geojsonl.7z` | Local Government Directory | GeoJSONL (7z) |
| `SOI_Subdistricts.parquet` | Survey of India | Parquet |
| `SOI_Subdistricts.pmtiles` | Survey of India | PMTiles |
| `SOI_Subdistricts.geojsonl.7z` | Survey of India | GeoJSONL (7z) |

### Cleaned GeoParquet

| Source layer | Rows | Repaired | Original | Cleaned |
| --- | ---: | ---: | --- | --- |
| SOI Subdistricts | 4,723 | 131 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/subdistricts/SOI_Subdistricts.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/subdistricts/SOI_Subdistricts.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/subdistricts/cleaned-SOI_Subdistricts.parquet) |
| LGD Subdistricts | 6,471 | 132 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/subdistricts/LGD_Subdistricts.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/subdistricts/LGD_Subdistricts.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/subdistricts/cleaned-LGD_Subdistricts.parquet) |

The 4,723 SOI and 6,471 LGD rows come from distinct editions. SOI has no subdistrict code field. LGD codes can repeat. These layers retain source overlaps, including a disputed area in SOI.

Use one version per layer. The cleaned GeoParquets preserve every record and repair polygon rings only. The PMTiles and archives still contain the original editions. See the [checks, row numbers and rebuild instructions](../geometry-checks/).

### Download

The command below retrieves the whole release, including both versions. Use the table above for individual files.

```bash
gh release download admin/subdistricts -R yashveeeeeeer/india-geodata
```

## Sources

| Source | Description |
|--------|-------------|
| LGD | Local Government Directory, Ministry of Panchayati Raj |
| SOI | Survey of India |

## Coordinate Reference System

WGS 84 (EPSG:4326)

## License

CC0 (Public Domain)
