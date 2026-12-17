# Village Boundaries

[Compare editions, download files and cite this dataset](https://yashveeeeeeer.github.io/india-geodata/datasets/admin-villages/)

Village-level administrative boundaries and point locations for India.

## Checked polygons, 17 December 2026

| Source layer | Rows | Repaired | Null geometry | Original | Cleaned |
| --- | ---: | ---: | ---: | --- | --- |
| SOI villages | 569,625 | 876 | 15 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/villages/SOI_villages.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/villages/cleaned-SOI_villages.parquet) |
| LGD villages | 584,615 | 967 | 12 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/villages/LGD_Villages.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/villages/cleaned-LGD_Villages.parquet) |
| Bhuvan villages | 566,959 | 596 | 22 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/villages/bhuvan_villages.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/villages/cleaned-bhuvan_villages.parquet) |

Choose one version of each layer. The cleaned GeoParquets keep every original row and attribute. Use `source_row` for the original one-based position within each file. Check `geometry_status` before mapping. A null geometry means a usable footprint could not be verified. It does not mean zero area. Exclude these rows from spatial joins and area totals.

The three sources describe different village editions. SOI retains 15 rows with null geometry, LGD 12 and Bhuvan 22. SOI village codes can repeat and 282,247 records lack a Vill_LGD value. The zero third coordinate on 18,699 SOI records is not a measured elevation. The village point layer and the Jammu and Kashmir layer are unchanged.

Only the new GeoParquets contain the repairs. The original archives and tiles remain available. Source dates are unverified. Valid polygons can overlap, and original measurement fields are unchanged. Recalculate areas from the checked geometry for analysis.

[Read the verification results and rebuild instructions](../rural-checks/).

## Files

All files are distributed via GitHub Releases under the tag **`admin/villages`**.

| File | Source | Format |
|------|--------|--------|
| `LGD_Villages.parquet` | Local Government Directory | Parquet |
| `LGD_Villages.pmtiles` | Local Government Directory | PMTiles |
| `LGD_Villages.geojsonl.7z` | Local Government Directory | GeoJSONL (7z) |
| `SOI_villages.parquet` | Survey of India | Parquet |
| `SOI_Villages.pmtiles` | Survey of India | PMTiles |
| `SOI_Villages.geojsonl.7z` | Survey of India | GeoJSONL (7z) |
| `bhuvan_villages.parquet` | Bhuvan (ISRO) | Parquet |
| `bhuvan_villages.pmtiles` | Bhuvan (ISRO) | PMTiles |
| `bhuvan_villages.geojsonl.7z` | Bhuvan (ISRO) | GeoJSONL (7z) |
| `SOI_VILLAGE_POINT.parquet` | Survey of India | Parquet |
| `SOI_VILLAGE_POINT.pmtiles` | Survey of India | PMTiles |
| `SOI_VILLAGE_POINT.geojsonl.7z` | Survey of India | GeoJSONL (7z) |
| `Bhuvan_JK_Villages.parquet` | Bhuvan (ISRO) | Parquet |
| `Bhuvan_JK_Villages.pmtiles` | Bhuvan (ISRO) | PMTiles |
| `Bhuvan_JK_Villages.geojsonl.7z` | Bhuvan (ISRO) | GeoJSONL (7z) |


### Download

The release command retrieves all files, including both versions.

```bash
gh release download admin/villages -R yashveeeeeeer/india-geodata
```

## Sources

| Source | Description |
|--------|-------------|
| LGD | Local Government Directory, Ministry of Panchayati Raj |
| SOI | Survey of India (polygons and point locations) |
| Bhuvan | ISRO Bhuvan geoportal |

## Notes

- `SOI_VILLAGE_POINT` contains village centroid point geometries rather than
  polygon boundaries.
- `Bhuvan_JK_Villages` contains village boundaries specifically for Jammu &
  Kashmir.

## Coordinate Reference System

WGS 84 (EPSG:4326)

## License

CC0 (Public Domain)
