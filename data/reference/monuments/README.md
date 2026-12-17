# Archaeological Monuments and Boundaries

4,103 Bhuvan site points and 9,153 protected, prohibited and regulated boundaries. A separate Wikidata register has 3,957 records with ASI identifiers, including 2,894 mapped locations.

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-bhuvan-boundaries.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-monuments-2026-12/cleaned-bhuvan-boundaries.gpkg.zip) | 9,153 | GeoPackage · ZIP | 14.8 MB |
| [cleaned-bhuvan-boundaries.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-monuments-2026-12/cleaned-bhuvan-boundaries.parquet) | 9,153 | GeoParquet | 17.1 MB |
| [cleaned-bhuvan-index.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-monuments-2026-12/cleaned-bhuvan-index.csv) | 14,289 | CSV | 3.1 MB |
| [cleaned-bhuvan-sites.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-monuments-2026-12/cleaned-bhuvan-sites.gpkg.zip) | 4,103 | GeoPackage · ZIP | 326 KB |
| [cleaned-bhuvan-sites.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-monuments-2026-12/cleaned-bhuvan-sites.parquet) | 4,103 | GeoParquet | 228 KB |
| [cleaned-monument-locations.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-monuments-2026-12/cleaned-monument-locations.gpkg.zip) | 2,894 | GeoPackage · ZIP | 200 KB |
| [cleaned-monument-locations.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-monuments-2026-12/cleaned-monument-locations.parquet) | 2,894 | GeoParquet | 139 KB |
| [cleaned-monument-register.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-monuments-2026-12/cleaned-monument-register.csv) | 3,957 | CSV | 476 KB |
| [raw-bhuvan-boundaries.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-monuments-2026-12/raw-bhuvan-boundaries.parquet) | 10,006 | GeoParquet | 16.7 MB |
| [raw-bhuvan-sites.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-monuments-2026-12/raw-bhuvan-sites.parquet) | 4,283 | GeoParquet | 354 KB |
| [raw-monuments.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-monuments-2026-12/raw-monuments.parquet) | 3,957 | GeoParquet | 197 KB |

## Reading the data

Use feature_id to join each Bhuvan map to the Bhuvan index. It records the original labels, map labels, corrections and repeated features. The boundary layer contains 3,074 protected, 3,012 prohibited and 3,067 regulated features. The three classes can overlap. Consult the relevant notification for official limits.

Use wikidata to join the separate register and location map. Some ASI identifiers appear on more than one item. The two sources overlap and use different codes. Keep their counts separate.

## Checks

The Bhuvan extract labels 144 West Bengal site records and 399 boundary records as Sikkim. Their coordinates, Kolkata Circle and KOLWB codes agree on West Bengal. We retained the three KOLSK sites in Sikkim. The index records other state corrections supported by the district or former jurisdiction.

We grouped 152 repeated point records and 705 repeated boundaries. We withheld 28 site records with uncertain locations. Of 10,006 boundary records, 31 were lines, 114 failed geographic checks and three failed the geometry repair checks. We kept the original shapes in the raw files.

The Wikidata register has 3,899 distinct ASI identifiers. It retains 1,042 items without coordinates and 21 with unresolved locations outside the mapped subset.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw downloads and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/monuments.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/monuments.py source output
```

## Sources

- [Bhuvan monuments and boundaries](https://github.com/ramSeraph/indian_facilities/releases/tag/cultural)
- [ASI identifiers in Wikidata](https://bharatlas.com/view/asi_monuments)
- [List of centrally protected monuments](https://asi.nic.in/admin/whatsnew/download/719)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

Bhuvan layers via Indian Open Maps retain their source terms. Wikidata records via bharatlas are CC0. Boundary checks use LGD, Indian Open Maps, Survey of India and DataMeet.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/reference-monuments/)
