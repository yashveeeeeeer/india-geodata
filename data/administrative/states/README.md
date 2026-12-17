# State Boundaries

[Compare editions, download files and cite this dataset](https://yashveeeeeeer.github.io/india-geodata/datasets/admin-states/)

State and Union Territory boundaries of India.

## In-Repository Files

The `datameet/` subfolder contains a shapefile from the DataMeet community:

| File | Description |
|------|-------------|
| `datameet/Admin2.*` | State boundaries shapefile (SHP, DBF, SHX, PRJ) |

## Release Files

Available under the GitHub release tag **`admin/states`**.

| File | Source | Format |
|------|--------|--------|
| `LGD_States.parquet` | Local Government Directory | Parquet |
| `LGD_States.pmtiles` | Local Government Directory | PMTiles |
| `LGD_States.geojsonl.7z` | Local Government Directory | GeoJSONL (7z) |
| `SOI_States.parquet` | Survey of India | Parquet |
| `SOI_States.pmtiles` | Survey of India | PMTiles |
| `SOI_States.geojsonl.7z` | Survey of India | GeoJSONL (7z) |
| `bhuvan_states.parquet` | Bhuvan (ISRO) | Parquet |
| `bhuvan_states.pmtiles` | Bhuvan (ISRO) | PMTiles |
| `bhuvan_states.geojsonl.7z` | Bhuvan (ISRO) | GeoJSONL (7z) |

### Cleaned GeoParquet

| Source layer | Rows | Repaired | Original | Cleaned |
| --- | ---: | ---: | --- | --- |
| SOI States | 40 | 11 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/SOI_States.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/SOI_States.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) |
| LGD States | 36 | 3 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/LGD_States.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/LGD_States.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-LGD_States.parquet) |
| Bhuvan states | 37 | 2 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/bhuvan_states.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/bhuvan_states.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-bhuvan_states.parquet) |

The SOI file has 36 state or union territory rows and four disputed-area rows with code zero. The separate LGD and Bhuvan editions have 36 and 37 rows. Polygons can overlap, including 21 pairs in SOI.

Use one version per layer. The cleaned GeoParquets preserve every record and repair polygon rings only. The PMTiles and archives still contain the original editions. See the [checks, row numbers and rebuild instructions](../geometry-checks/).

### Download

The command below retrieves the whole release, including both versions. Use the table above for individual files.

```bash
gh release download admin/states -R yashveeeeeeer/india-geodata
```

## Sources

| Source | Description |
|--------|-------------|
| LGD | Local Government Directory, Ministry of Panchayati Raj |
| SOI | Survey of India |
| Bhuvan | ISRO Bhuvan geoportal |
| DataMeet | DataMeet community maps |

## Coordinate Reference System

WGS 84 (EPSG:4326)

## License

- **Release files**: CC0 (Public Domain)
- **DataMeet files**: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
