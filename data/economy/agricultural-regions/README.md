# Agro-Climatic Zones and Agro-Ecological Regions

Maps of 15 agro-climatic zones and 20 agro-ecological regions. The district table gives the area and share of each region within 783 districts.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-agricultural-regions/)

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-agro-climatic.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-agricultural-regions-2026-12/cleaned-agro-climatic.gpkg.zip) | 15 | GeoPackage · ZIP | 3.7 MB |
| [cleaned-agro-climatic.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-agricultural-regions-2026-12/cleaned-agro-climatic.parquet) | 15 | GeoParquet | 4.6 MB |
| [cleaned-agro-ecological.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-agricultural-regions-2026-12/cleaned-agro-ecological.gpkg.zip) | 20 | GeoPackage · ZIP | 3.4 MB |
| [cleaned-agro-ecological.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-agricultural-regions-2026-12/cleaned-agro-ecological.parquet) | 20 | GeoParquet | 4.3 MB |
| [cleaned-district-region-coverage.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-agricultural-regions-2026-12/cleaned-district-region-coverage.csv) | 1,566 | CSV | 142 KB |
| [cleaned-district-region-shares.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-agricultural-regions-2026-12/cleaned-district-region-shares.csv) | 2,428 | CSV | 228 KB |
| [raw-agro-climatic.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-agricultural-regions-2026-12/raw-agro-climatic.parquet) | 15 | GeoParquet | 4.0 MB |
| [raw-agro-ecological.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-agricultural-regions-2026-12/raw-agro-ecological.parquet) | 20 | GeoParquet | 3.7 MB |

## Reading the data

Use system and region_code together. Each classification covers India independently. Join district records using state_lgd and dist_lgd. The table lists positive intersections. District shares are fractions of the full district area, including land outside the available coverage.

The coverage table gives the uncovered share for each district and system. The field conflict_km2 measures the portion excluded because two regions in the same classification claimed it. The source_name field retains the original label. A district's land shares alone cannot allocate crop production.

## Checks

The source area fields disagree with the geometry. We calculated areas in EPSG:6933, split the boundaries at intersections and excluded areas claimed by multiple regions. This removed 340 square metres from the climatic classification and 134,984 square metres from the ecological classification, counting each disputed patch once. In each system 45 districts have less than 99% coverage. Shares retain the gaps.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw downloads and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/regions.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/regions.py source output
```

## Sources

- [Agro-climatic zones](https://bharatlas.com/view/agro_climatic_zones)
- [Agro-ecological regions](https://bharatlas.com/view/agro_ecological_zones)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)

## Terms

Planning Commission and ICAR-NBSS&LUP layers via bharatlas, CC BY 4.0. Changes include corrected labels, exclusion of overlaps and recalculated areas. District intersections use LGD via Indian Open Maps.

[Reuse terms](https://creativecommons.org/licenses/by/4.0/)
