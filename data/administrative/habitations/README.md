# Habitation and Settlement Data

Habitation-level and settlement-area datasets for India, including point
locations and built-up area polygons from multiple sources.

## Checked polygons, 17 December 2026

| Source layer | Rows | Repaired | Null geometry | Original | Cleaned |
| --- | ---: | ---: | ---: | --- | --- |
| SOI village blocks | 3,021,330 | 8,168 | 2,280 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/habitations/SOI_HumanSettlements_VILLAGE_BLOCKS.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/habitations/cleaned-SOI_HumanSettlements_VILLAGE_BLOCKS.parquet) |
| GatiShakti settlement areas 00 | 842,304 | 585 | 25 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/habitations/GatiShakti_Settlement_Areas.00.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/habitations/cleaned-GatiShakti_Settlement_Areas.00.parquet) |
| GatiShakti settlement areas 01 | 847,552 | 242 | 50 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/habitations/GatiShakti_Settlement_Areas.01.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/habitations/cleaned-GatiShakti_Settlement_Areas.01.parquet) |

Choose one version of each layer. The cleaned GeoParquets keep every original row and attribute. Use `source_row` for the original one-based position within each file. Check `geometry_status` before mapping. A null geometry means a usable footprint could not be verified. It does not mean zero area. Exclude these rows from spatial joins and area totals.

SOI village blocks represent settlement features. Village and block names can repeat. The GeoJSONL archive also has two empty MultiPolygons in Deoria (object IDs 1995980 and 1996260) absent from the source Parquet. No archive-only rows were added. GatiShakti is a different layer. Use both settlement-area parts from the same version and retain the part name with the row number.

Only the new GeoParquets contain the repairs. The original archives and tiles remain available. Source dates are unverified. Valid polygons can overlap, and original measurement fields are unchanged. Recalculate areas from the checked geometry for analysis.

[Read the verification results and rebuild instructions](../rural-checks/).

## Files

All files are distributed via GitHub Releases under the tag **`admin/habitations`**.

| File | Source | Format |
|------|--------|--------|
| `PMGSY_Habitations.parquet` | PMGSY | Parquet |
| `PMGSY_Habitations.pmtiles` | PMGSY | PMTiles |
| `PMGSY_Habitations.geojsonl.7z` | PMGSY | GeoJSONL (7z) |
| `SOI_HumanSettlements_HUTS.parquet` | Survey of India | Parquet |
| `SOI_HumanSettlements_HUTS.pmtiles` | Survey of India | PMTiles |
| `SOI_HumanSettlements_HUTS.geojsonl.7z` | Survey of India | GeoJSONL (7z) |
| `SOI_HumanSettlements_VILLAGE_BLOCKS.parquet` | Survey of India | Parquet |
| `SOI_HumanSettlements_VILLAGE_BLOCKS.pmtiles` | Survey of India | PMTiles |
| `SOI_HumanSettlements_VILLAGE_BLOCKS.geojsonl.7z` | Survey of India | GeoJSONL (7z) |
| `SOI_places.parquet` | Survey of India | Parquet |
| `SOI_places.pmtiles` | Survey of India | PMTiles |
| `SOI_places.geojsonl.7z` | Survey of India | GeoJSONL (7z) |
| `karmashapes_points_v0.parquet` | KarmaShapes | Parquet |
| `karmashapes_points_v0.pmtiles` | KarmaShapes | PMTiles |
| `karmashapes_points_v0.geojsonl.7z` | KarmaShapes | GeoJSONL (7z) |
| `karmashapes_polygons_v0.parquet` | KarmaShapes | Parquet |
| `karmashapes_polygons_v0.pmtiles` | KarmaShapes | PMTiles |
| `karmashapes_polygons_v0.geojsonl.7z` | KarmaShapes | GeoJSONL (7z) |
| `GatiShakti_Settlement_Areas.00.parquet` | PM GatiShakti | Parquet |
| `GatiShakti_Settlement_Areas.01.parquet` | PM GatiShakti | Parquet |
| `GatiShakti_Settlement_Areas.parquet.meta.json` | PM GatiShakti | Partition extents |
| `GatiShakti_Settlement_Areas.pmtiles` | PM GatiShakti | PMTiles |
| `GatiShakti_Settlement_Areas.geojsonl.7z` | PM GatiShakti | GeoJSONL (7z) |
| `ESRI_Sentinel2_10m_2023_Builtup_Area.parquet` | ESRI / Sentinel-2 | Parquet |
| `ESRI_Sentinel2_10m_2023_Builtup_Area.pmtiles` | ESRI / Sentinel-2 | PMTiles |
| `ESRI_Sentinel2_10m_2023_Builtup_Area.geojsonl.7z` | ESRI / Sentinel-2 | GeoJSONL (7z) |
| `JJM.zip` | Jal Jeevan Mission | CSV tables (ZIP) |
| `PMGSY_Masterdata.csv` | PMGSY | CSV |
| `PMGSY_Masterdata.corrections.csv` | PMGSY | CSV |


### Repaired: PMGSY_Habitations

72 of the 1,045,426 habitations sat outside India. The files were repaired in
November 2026. 39 had latitude and longitude the wrong way round: they are
swapped back, and all 39 now sit in their own state. The other 33 had unusable
coordinates, some of them near-infinite, so they now have no geometry; their
other columns are kept. Nothing else in the files changed. The fix is
[`scripts/repair-points-outside-india.py`](../../../scripts/repair-points-outside-india.py).

### Download

The release command retrieves all files, including both versions.

```bash
gh release download admin/habitations -R yashveeeeeeer/india-geodata
```

## Sources

| Source | Description |
|--------|-------------|
| PMGSY | Pradhan Mantri Gram Sadak Yojana habitation points |
| SOI | Survey of India -- human settlements (HUTS, VILLAGE_BLOCKS) and places |
| KarmaShapes | Settlement points and boundary polygons |
| PM GatiShakti | Settlement area polygons from the GatiShakti platform |
| ESRI / Sentinel-2 | Built-up area derived from Sentinel-2 satellite imagery |
| JJM | Jal Jeevan Mission habitation data |

## Coordinate Reference System

WGS 84 (EPSG:4326)

## License

CC0 (Public Domain)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/admin-habitations/)
