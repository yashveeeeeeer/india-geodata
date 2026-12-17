# Industrial Parks and Estates

2,775 industrial park footprints and 1,350 point records from GatiShakti. Separate layers give the park name, type, sector and location.

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-park-footprints.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-industrial-parks-2026-12/cleaned-park-footprints.gpkg.zip) | 2,775 | GeoPackage · ZIP | 5.6 MB |
| [cleaned-park-footprints.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-industrial-parks-2026-12/cleaned-park-footprints.parquet) | 2,775 | GeoParquet | 6.6 MB |
| [cleaned-park-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-industrial-parks-2026-12/cleaned-park-index.csv) | 4,248 | CSV | 185 KB |
| [cleaned-park-points.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-industrial-parks-2026-12/cleaned-park-points.gpkg.zip) | 1,350 | GeoPackage · ZIP | 118 KB |
| [cleaned-park-points.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-industrial-parks-2026-12/cleaned-park-points.parquet) | 1,350 | GeoParquet | 90 KB |
| [raw-industrial-parks.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-industrial-parks-2026-12/raw-industrial-parks.parquet) | 4,248 | GeoParquet | 5.6 MB |

## Reading the data

Use the footprints for mapped land boundaries. Point records give a location only. A park can have several features. The index links each source objectid to a retained feature or a reason for exclusion.

The source mixes Census and LGD codes. We kept st_lgc, dist_lgc and dist_cencd as supplied. The state_lgd and dist_lgd fields come from the point location or a point inside the footprint. A footprint may extend into another district. Use code_differs and district_name_differs to review discrepancies.

## Checks

The source contains 4,248 features. We repaired two invalid polygons and checked the area change in an equal-area projection. We grouped 71 repeated features with matching geometry and published attributes. We kept distinct features that share geometry and flagged them with shared_shape. We excluded 24 state conflicts, 14 features outside the reference outline, nine unnamed records, four unresolved district matches and one line. The cleaned layers omit contact and account fields.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw download and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/parks.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/parks.py source output
```

## Sources

- [GatiShakti industrial parks](https://github.com/ramSeraph/indian_industries/releases/tag/general)
- [District code comparison](https://mahavillages.mahabhumi.gov.in/all_list.php)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

GatiShakti industrial park data via Indian Open Maps. Reference boundaries from LGD, Indian Open Maps, Survey of India and DataMeet. Original source terms apply.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-industrial-parks/)
