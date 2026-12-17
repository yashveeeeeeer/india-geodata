# District Boundaries

District-level administrative boundaries of India.

## In-Repository Files

Census shapefiles from DataMeet are stored directly in the repository:

| Directory | Description |
|-----------|-------------|
| `census-2001/` | District boundaries from Census 2001 (shapefile) |
| `census-2011/` | District boundaries from Census 2011 (shapefile) |

## Release Files

Available under the GitHub release tag **`admin/districts`**.

| File | Source | Format |
|------|--------|--------|
| `LGD_Districts.parquet` | Local Government Directory | Parquet |
| `LGD_Districts.pmtiles` | Local Government Directory | PMTiles |
| `LGD_Districts.geojsonl.7z` | Local Government Directory | GeoJSONL (7z) |
| `SOI_Districts.parquet` | Survey of India | Parquet |
| `SOI_Districts.pmtiles` | Survey of India | PMTiles |
| `SOI_Districts.geojsonl.7z` | Survey of India | GeoJSONL (7z) |
| `bhuvan_districts.parquet` | Bhuvan (ISRO) | Parquet |
| `bhuvan_districts.pmtiles` | Bhuvan (ISRO) | PMTiles |
| `bhuvan_districts.geojsonl.7z` | Bhuvan (ISRO) | GeoJSONL (7z) |

### Cleaned GeoParquet

| Source layer | Rows | Repaired | Original | Cleaned |
| --- | ---: | ---: | --- | --- |
| SOI Districts | 742 | 70 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/SOI_Districts.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/SOI_Districts.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/cleaned-SOI_Districts.parquet) |
| LGD Districts | 785 | 10 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/cleaned-LGD_Districts.parquet) |
| Bhuvan districts | 663 | 20 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/bhuvan_districts.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/bhuvan_districts.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/cleaned-bhuvan_districts.parquet) |

Do not sum these footprints as a mutually exclusive national partition. In LGD, Jalore contains Sanchor (about 4,833 km² of overlap). Bhuvan includes only West for Delhi. SOI retains 11 rows without a district code.

Use one version per layer. The cleaned GeoParquets preserve every record and repair polygon rings only. The PMTiles and archives still contain the original editions. See the [checks, row numbers and rebuild instructions](../geometry-checks/).

### Download

The command below retrieves the whole release, including both versions. Use the table above for individual files.

```bash
gh release download admin/districts -R yashveeeeeeer/india-geodata
```

## Sources

- **DataMeet**: Census 2001 and Census 2011 district boundaries from the
  [DataMeet Maps repository](https://github.com/datameet/maps).
- **LGD**: Local Government Directory, Ministry of Panchayati Raj.
- **SOI**: Survey of India.
- **Bhuvan**: ISRO Bhuvan geoportal.

## Coordinate Reference System

WGS 84 (EPSG:4326)

## License

- **Release files**: CC0 (Public Domain)
- **DataMeet district files**: [CC BY 2.5 India](https://creativecommons.org/licenses/by/2.5/in/), as declared in the [dataset-specific README](https://github.com/datameet/maps/blob/master/Districts/README.md).
