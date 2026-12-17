# Village Household Tap Connections

Households with tap connections in 481,760 villages across 626 districts. The figures come from the May 2024 Jal Jeevan Mission archive.

## Downloads

Files starting with `raw-` are unchanged source downloads. Files starting with `cleaned-` contain the checked records.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-village-taps.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-village-taps-2026-12/cleaned-village-taps.csv) | 481,760 | CSV | 38.6 MB |
| [cleaned-village-taps.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-village-taps-2026-12/cleaned-village-taps.gpkg.zip) | 481,760 | GeoPackage · ZIP | 499.0 MB |
| [cleaned-village-taps.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-village-taps-2026-12/cleaned-village-taps.parquet) | 481,760 | GeoParquet | 510.2 MB |
| [raw-jjm.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-village-taps-2026-12/raw-jjm.zip) | Multiple tables | ZIP | 134.4 MB |

## Reading the data

The raw ZIP contains habitation records and village code tables. The cleaned files sum households and tap connections within each JJM village and join one village polygon by LGD code. The field tap_pct is 100 times taps divided by households. For larger areas, divide the summed counts. Coverage varies by district.

The archive date records an update to the files. Household reporting dates are unverified. A connection count alone cannot establish whether water was available every day.

## Checks

We checked 1,688,609 habitations in 581,474 JJM villages. The join requires complete household counts, a positive denominator, a unique match in both directions, one polygon record and a consistent state. Of 481,761 matches, 773 polygons passed repair checks. LGD village 440980 was withheld because repair changed its area by more than 1%. The remaining records contain 173,965,445 households and 133,046,868 tap connections.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Place the raw download and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) and [LGD_Villages.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/villages/LGD_Villages.parquet) in a source folder. From the repository root, run the [build script](../../../scripts/release_layers/taps.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio.

```sh
python scripts/release_layers/taps.py source output
```

## Sources

- [Jal Jeevan Mission](https://ejalshakti.gov.in/JJMReport/)
- [Habitation archive and update notes](https://github.com/ramSeraph/indian_admin_boundaries/releases/tag/habitations)
- [Village boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fvillages)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)

## Terms

The raw files retain the original source terms. Credit DataMeet, Indian Open Maps and the original government agencies for the source layers.

[Reuse terms](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/water-village-taps/)
