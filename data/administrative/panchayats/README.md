# Panchayat Boundaries

Panchayat-level administrative boundaries of India.

## Checked polygons, 17 December 2026

| Source layer | Rows | Repaired | Null geometry | Original | Cleaned |
| --- | ---: | ---: | ---: | --- | --- |
| LGD panchayats | 319,287 | 872 | 15 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/panchayats/LGD_panchayats.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/panchayats/cleaned-LGD_panchayats.parquet) |
| Bhuvan panchayats | 246,060 | 591 | 18 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/panchayats/bhuvan_panchayats.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/panchayats/cleaned-bhuvan_panchayats.parquet) |

Choose one version of each layer. The cleaned GeoParquets keep every original row and attribute. Use `source_row` for the original one-based position within each file. Check `geometry_status` before mapping. A null geometry means a usable footprint could not be verified. It does not mean zero area. Exclude these rows from spatial joins and area totals.

Use the file name and source row to trace a feature. LGD gpcode is missing on 53,275 records and can repeat. Bhuvan contains non-panchayat labels including Forest and placeholder codes such as 999999999. The eGramSwaraj activity files are unchanged.

Only the new GeoParquets contain the repairs. The original archives and tiles remain available. Source dates are unverified. Valid polygons can overlap, and original measurement fields are unchanged. Recalculate areas from the checked geometry for analysis.

[Read the verification results and rebuild instructions](../rural-checks/).

## Files

All files are distributed via GitHub Releases under the tag **`admin/panchayats`**.

| File | Source | Format |
|------|--------|--------|
| `LGD_panchayats.parquet` | Local Government Directory | Parquet |
| `LGD_Panchayats.pmtiles` | Local Government Directory | PMTiles |
| `LGD_Panchayats.geojsonl.7z` | Local Government Directory | GeoJSONL (7z) |
| `bhuvan_panchayats.parquet` | Bhuvan (ISRO) | Parquet |
| `bhuvan_panchayats.pmtiles` | Bhuvan (ISRO) | PMTiles |
| `bhuvan_panchayats.geojsonl.7z` | Bhuvan (ISRO) | GeoJSONL (7z) |
| `egramswaraj_activities.parquet` | eGramSwaraj | Parquet |
| `egramswaraj_activities.pmtiles` | eGramSwaraj | PMTiles |
| `egramswaraj_activities.geojsonl.7z` | eGramSwaraj | GeoJSONL (7z) |


### Repaired: egramswaraj_activities

5 of the 7,360,307 activities had 1 or 2 of their points at 0°N 0°E, off the
coast of Africa, which made "Zoom to layer" in QGIS take in Africa. The files
were repaired in November 2026: those 6 points are gone, and the 5 activities
keep their other points, which are in India. Nothing else in the files changed.
The fix is
[`scripts/repair-points-outside-india.py`](../../../scripts/repair-points-outside-india.py).

### Known problem: points just outside India

About 1,500 points, in about 900 activities, still sit outside India's outline.
Most are within a kilometre of the border or coast. About 280 are more than 5 km
out, some in neighbouring countries, and are probably wrong. They are left as
they are, because nothing in the row says where they should be.

### Download

The release command retrieves all files, including both versions.

```bash
gh release download admin/panchayats -R yashveeeeeeer/india-geodata
```

## Sources

| Source | Description |
|--------|-------------|
| LGD | Local Government Directory, Ministry of Panchayati Raj |
| Bhuvan | ISRO Bhuvan geoportal |
| eGramSwaraj | eGramSwaraj portal (activity/asset locations) |

## Coordinate Reference System

WGS 84 (EPSG:4326)

## License

CC0 (Public Domain)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/admin-panchayats/)
