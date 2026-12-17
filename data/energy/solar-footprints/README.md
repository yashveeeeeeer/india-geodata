# Solar Installation Footprints

Satellite detections of solar installations in 2018 and 2023. District figures measure the land covered by detected arrays in hectares.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/energy-solar-footprints/)

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-solar-2018.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solar-footprints-2026-12/cleaned-solar-2018.gpkg.zip) | 2,734 | GeoPackage · ZIP | 1.1 MB |
| [cleaned-solar-2018.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solar-footprints-2026-12/cleaned-solar-2018.parquet) | 2,734 | GeoParquet | 1.1 MB |
| [cleaned-solar-2023.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solar-footprints-2026-12/cleaned-solar-2023.gpkg.zip) | 4,528 | GeoPackage · ZIP | 2.2 MB |
| [cleaned-solar-2023.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solar-footprints-2026-12/cleaned-solar-2023.parquet) | 4,528 | GeoParquet | 2.4 MB |
| [cleaned-solar-by-district.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solar-footprints-2026-12/cleaned-solar-by-district.csv) | 382 | CSV | 19 KB |
| [cleaned-solar-parts.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solar-footprints-2026-12/cleaned-solar-parts.csv) | 7,265 | CSV | 699 KB |
| [raw-solar-2018.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solar-footprints-2026-12/raw-solar-2018.parquet) | 1,669 | GeoParquet | 1.1 MB |
| [raw-solar-2023.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-solar-footprints-2026-12/raw-solar-2023.parquet) | 2,817 | GeoParquet | 2.4 MB |

## Reading the data

Use edition and dist_lgd for the district table. Only districts with mapped area appear. Coverage varies between editions. Compare areas only where both surveys have coverage. Missing districts have no estimate. A polygon can cover part of an installation. Counts cannot establish generating capacity or the number of plants.

Join the part index to each map using kept_key in the index and part_key in the map. Source rows start at one. Source identifiers repeat. The point codes locate an interior point and state_differs flags a difference from the source state. District area uses the actual footprint on each side of a boundary.

## Checks

The two source files contain 1,669 and 2,817 multipart records. We repaired 15 geometries in 2018 and 25 in 2023 without measurable loss of area. Three repeated parts were grouped in 2023. The maps retain 2,734 parts in 2018 and 4,528 in 2023. We dissolved overlaps before measuring area in EPSG:6933. District areas reconcile to the union in each edition.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw downloads and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/solar.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/solar.py source output
```

## Sources

- [Solar panel footprints](https://github.com/ramSeraph/indian_power_infra/releases/tag/power-sources)
- [Satellite extraction method](https://vedas.sac.gov.in/vcms/en/)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

Solar footprint data from ISRO VEDAS via Indian Open Maps. Credit to the DataMeet community. District and outline checks use LGD, Survey of India and DataMeet. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)
