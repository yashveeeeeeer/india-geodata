# Administrative polygon repairs

On 17 December 2026, 576 of 33,673 records needed polygon repairs across 11 GeoParquet files. The cleaned copies contain all 33,673 records. Every polygon is valid and nonempty. For Survey of India (SOI), this includes 11 repairs among 40 state records and 70 among 742 district records.

Choose **one file per layer**. The original GeoParquet, GeoJSONL archive and PMTiles remain available. Only the separate `cleaned-` GeoParquets contain these changes. Use the original for exact replication of the source. The cleaned copies are useful when invalid rings prevent a spatial operation. A valid polygon can still overlap a neighbouring unit.

| Source layer | Rows | Repaired | Original | Cleaned |
| --- | ---: | ---: | --- | --- |
| SOI States | 40 | 11 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/SOI_States.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/SOI_States.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-SOI_States.parquet) |
| SOI Districts | 742 | 70 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/SOI_Districts.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/SOI_Districts.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/cleaned-SOI_Districts.parquet) |
| SOI Subdistricts | 4,723 | 131 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/subdistricts/SOI_Subdistricts.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/subdistricts/SOI_Subdistricts.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/subdistricts/cleaned-SOI_Subdistricts.parquet) |
| LGD States | 36 | 3 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/LGD_States.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/LGD_States.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-LGD_States.parquet) |
| LGD Districts | 785 | 10 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/cleaned-LGD_Districts.parquet) |
| LGD Subdistricts | 6,471 | 132 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/subdistricts/LGD_Subdistricts.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/subdistricts/LGD_Subdistricts.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/subdistricts/cleaned-LGD_Subdistricts.parquet) |
| Bhuvan states | 37 | 2 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/bhuvan_states.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/bhuvan_states.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/cleaned-bhuvan_states.parquet) |
| Bhuvan districts | 663 | 20 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/bhuvan_districts.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/bhuvan_districts.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/cleaned-bhuvan_districts.parquet) |
| LGD Blocks | 7,146 | 152 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/LGD_Blocks.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/LGD_Blocks.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/cleaned-LGD_Blocks.parquet) |
| Bhuvan blocks | 6,393 | 43 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/bhuvan_blocks.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/bhuvan_blocks.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/cleaned-bhuvan_blocks.parquet) |
| PMGSY Blocks | 6,637 | 2 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/PMGSY_Blocks.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/PMGSY_Blocks.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/blocks/cleaned-PMGSY_Blocks.parquet) |

## What changed

The build checks the original file hash and repairs only invalid geometries. It uses GEOS linework to split rings at crossings and retain polygonal faces under the even-odd rule. Crossing an edge toggles whether a point is inside. Traversing the same edge twice cancels it. Retraced spurs and collapsed lines or points carry no polygon area. The build refuses a result with no polygons.

A separate check compares the edges of each changed feature with its original. It cancels matching edges and splits the residual segments using exact rational arithmetic. Each added vertex must match one unique original crossing within 10⁻¹² degrees per coordinate. This tolerance only identifies floating-point representations of an intersection. The check then requires identical edges with odd multiplicity on both sides. This catches a lost lobe even if the remaining polygon is valid.

[Changes by source row](changes.csv) gives the original validity error, one-based GeoParquet row, part counts, crossing counts, WGS 84 area difference and both geometry hashes. [File hashes](layers.csv) identify the original GeoParquet, paired archive and cleaned GeoParquet. Each output matched a second build byte for byte.

A readback with DuckDB checked every exported row against the PyArrow source. All attributes, row order, schema, CRS, bounding box and the geometry bytes of the 33,097 previously valid records were preserved. All original geometries and attributes also matched the corresponding GeoJSONL records, including repeated records, regardless of archive order. The archive is another encoding of the same source. It cannot confirm the legal boundary or the reference year.

## Limits on area totals and joins

| Layer | Overlapping pairs | Interior rings | Points with one match out of five | Largest absolute area difference (m²) |
| --- | ---: | ---: | ---: | ---: |
| SOI States | 21 | 2,001 | 5 | 3.386963 |
| SOI Districts | 148 | 3,520 | 5 | 0.072788 |
| SOI Subdistricts | 383 | 6,020 | 5 | 0.381648 |
| LGD States | 3 | 1 | 5 | 0.000061 |
| LGD Districts | 12 | 5 | 5 | 0.000014 |
| LGD Subdistricts | 50 | 29 | 5 | 0.151525 |
| Bhuvan states | 5 | 85 | 5 | 0.000122 |
| Bhuvan districts | 642 | 18,928 | 4 | 4.977305 |
| LGD Blocks | 51 | 17 | 5 | 0.151525 |
| Bhuvan blocks | 2,988 | 21,951 | 3 | 4.977305 |
| PMGSY Blocks | 5,088 | 82,734 | 1 | 0.000008 |

Overlapping pairs count distinct row pairs whose interiors intersect in positive area. Shared edges alone do not count. Tiny slivers count, and one feature can occur in several pairs. Interior rings come from the full-precision union of each layer and may include real holes, slivers or gaps. They are not a count of missing administrative units. The area column compares the output with an oriented WGS 84 ring calculation on the input. An invalid ring has no unambiguous area, so the difference serves as a diagnostic only. Recompute measurements from geometry where needed. Source area and length fields are unchanged.

Point checks used longitude and latitude for New Delhi (77.209, 28.6139), Chennai (80.2707, 13.0827), Bengaluru (77.5946, 12.9716), Kavaratti (72.6369, 10.5669) and Port Blair (92.744, 11.667). Both [country outlines](../country/) cover all five. A point test cannot establish national completeness. Rural block coverage can exclude cities.

- [States](../states/) • The SOI file has 36 state or union territory rows and four disputed-area rows with code zero. The separate LGD and Bhuvan editions have 36 and 37 rows. Polygons can overlap, including 21 pairs in SOI.
- [Districts](../districts/) • Do not sum these footprints as a mutually exclusive national partition. In LGD, Jalore contains Sanchor (about 4,833 km² of overlap). Bhuvan includes only West for Delhi. SOI retains 11 rows without a district code.
- [Subdistricts](../subdistricts/) • The 4,723 SOI and 6,471 LGD rows come from distinct editions. SOI has no subdistrict code field. LGD codes can repeat. These layers retain source overlaps, including a disputed area in SOI.
- [Blocks](../blocks/) • These layers retain all source records. In Bhuvan 75 rows share footprints in 29 groups. In PMGSY 49 rows share footprints in 15 groups. Do not count a repeated footprint as a unique block or add overlapping areas.

These copies retain each source's coverage, attribution and licence. Check the linked layer notes for provider details. Reference dates vary or are unverified. The publication date describes the repairs. Track [remaining geometry checks](https://github.com/yashveeeeeeer/india-geodata/issues/175) and [coverage and identifier problems](https://github.com/yashveeeeeeer/india-geodata/issues/212) separately.

## Reproduce from local files

Run from the repository root using Python 3.12, PyArrow 26.0.1, Shapely 2.2.0 with GEOS 3.14.1, DuckDB 2.0.1, NumPy 2.5.5, pyproj 3.8.0, py7zr 1.1.4 and orjson 3.13.0. Place the 11 original GeoParquets and the matching `.geojsonl.7z` archives in `originals/`. Use a new output directory on a filesystem supporting hard links.

```bash
python scripts/clean_admin_polygons.py cleaned originals/*.parquet
python scripts/verify_admin_polygons.py originals cleaned checked.csv
python -m unittest discover -s tests -p test_admin_polygons.py
```

The first command accepts individual source paths or a shell-expanded list. The verifier checks all 11 pinned pairs and creates a new CSV to compare with [changes.csv](changes.csv). Existing outputs are never overwritten. A different input hash, output hash or unexplained edge fails the build.
