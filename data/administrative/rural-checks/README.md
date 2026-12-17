# Checked village, settlement and panchayat polygons

The eight cleaned GeoParquets retain all 6,997,732 rows. Of the 15,334 originally invalid geometries, 12,897 passed independent repair checks and 2,437 could not be verified. The latter have null geometry. All 6,995,295 non-null shapes are valid polygons. The 6,982,398 previously valid geometries retain their original WKB bytes.

| Source layer | Rows | Repaired | Null geometry | Original | Cleaned |
| --- | ---: | ---: | ---: | --- | --- |
| SOI villages | 569,625 | 876 | 15 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/villages/SOI_villages.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/villages/cleaned-SOI_villages.parquet) |
| SOI village blocks | 3,021,330 | 8,168 | 2,280 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/habitations/SOI_HumanSettlements_VILLAGE_BLOCKS.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/habitations/cleaned-SOI_HumanSettlements_VILLAGE_BLOCKS.parquet) |
| LGD villages | 584,615 | 967 | 12 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/villages/LGD_Villages.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/villages/cleaned-LGD_Villages.parquet) |
| LGD panchayats | 319,287 | 872 | 15 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/panchayats/LGD_panchayats.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/panchayats/cleaned-LGD_panchayats.parquet) |
| Bhuvan villages | 566,959 | 596 | 22 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/villages/bhuvan_villages.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/villages/cleaned-bhuvan_villages.parquet) |
| GatiShakti settlement areas 00 | 842,304 | 585 | 25 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/habitations/GatiShakti_Settlement_Areas.00.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/habitations/cleaned-GatiShakti_Settlement_Areas.00.parquet) |
| Bhuvan panchayats | 246,060 | 591 | 18 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/panchayats/bhuvan_panchayats.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/panchayats/cleaned-bhuvan_panchayats.parquet) |
| GatiShakti settlement areas 01 | 847,552 | 242 | 50 | [Parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/habitations/GatiShakti_Settlement_Areas.01.parquet) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/habitations/cleaned-GatiShakti_Settlement_Areas.01.parquet) |

Use one edition per source. For GatiShakti, use parts 00 and 01 together. The file name and `source_row` identify the original record, counting from one in each Parquet. Every original attribute and row position is retained. A village feature, a settlement polygon and a gram panchayat are different units. Multiple records can have the same code, name or footprint. Never sum across editions as unique villages.

## Using geometry_status

| Value | Rows | Meaning |
| --- | ---: | --- |
| `unchanged` | 6,982,398 | The source polygon passed the original check. |
| `repaired` | 12,890 | Rebuilt from source linework and checked against both the input edges and the ring structure. |
| `repaired_decimal` | 7 | The source has a junction at an existing decimal vertex. The additional edge proof below passed. |
| `withheld_collapsed` | 2,174 | No usable polygon survived either repair method. |
| `withheld_disagreement` | 233 | The candidate polygons failed the comparison between methods. |
| `withheld_boundary` | 26 | A source crossing or boundary could not be proved. |
| `withheld_area` | 4 | The signed-ring area comparison needs further source review. |

Filter on non-null geometry for mapping and area calculations. Retain the null records for attribution, coverage checks and non-spatial work. Null means the footprint is unresolved. Treating it as zero would understate area. Recompute measurements from geometry where appropriate. Source area and length attributes have not been recalculated. The unchanged PMTiles and GeoJSONL editions contain the original data.

[Layer hashes](layers.csv) pin the input and output files. [Row changes](changes.csv) identify each original error, both WKB hashes where an output exists, polygon part counts and the difference in oriented WGS 84 area in m². [Key checks](source-keys.csv) count blanks, zero or minus-one values and repetitions after the first occurrence. Additional placeholders such as Bhuvan's 999999999 can occur in the other codes. The file checks do not certify those codes as usable join keys.

## Tests and limits

The builder splits invalid rings at their intersections and retains polygonal faces using the even-odd rule. Traversing a segment twice cancels it. A second procedure compares the odd boundary segments with exact rational arithmetic after splitting at crossings. Any new vertex must correspond to a unique input intersection within 10⁻¹² degrees per axis. For the decimal cases only, a computed junction within this tolerance of a unique existing source vertex can use that vertex. The full edge check must then hold with rational decimal coordinates. No general snapping or rounding is applied.

The result must also agree with the GEOS structure method. Where the two footprints differ numerically, the symmetric difference must be at most 10⁻¹⁴ square degrees and at most 10⁻¹⁰ of the candidate area. The area review holds a shape when its absolute WGS 84 area difference exceeds both 10,000 m² and 1% of the repaired area. These are screening decisions for this edition. An invalid ring has no unique area, and passing these tests cannot establish a legal boundary.

For example, in the SOI villages file row 1 retains its original geometry. At Bicharpur (row 316360), the original decimal vertex at 80.6132373° E, 20.7258212° N lies exactly halfway between two endpoints. Reusing it resolves a floating-point remnant. Rows 307025 and 529886 reduce to lines. The Mandsaur record at row 257745 has a ring-area discrepancy of about 25.8 km² and is withheld. The original shape remains recoverable by file and row for every case.

Both builds matched byte for byte. DuckDB read every output against the PyArrow source. Checks covered attributes, row order, geometry type, validity, CRS and layer extent. The SOI villages metadata now declares the 18,699 geometries with a zero third coordinate. Geometry checks are planar, in longitude and latitude, except the reported ellipsoidal area diagnostic. Each layer was also inspected at national and local scale. In a sample of 24 repaired features per file, all 192 interior points lay within the repository's SOI national outline. Some features still overlap. The sample cannot establish complete coverage or absence of gaps.

All 569,625 SOI village records matched the GeoJSONL archive on ISO WKB and the eight fields VILLAGE, DISTRICT, STATE, OBJECTID, VILLAGE_C, SUBDISTRICT_C, STATE_C and DISTRICT_C. This comparison treats a missing property as null. Other property names vary between formats. The Parquet is the source of all output attributes.

All 3,021,330 SOI village-block records matched the original GeoJSONL archive on attributes and geometry, irrespective of order. Only the archive has two extra records, both empty MultiPolygons. In Deoria, object 1995980 is listed under Barhaj and 1996260 under Deoria. Neither supplies a usable polygon. See [the format reconciliation](https://github.com/yashveeeeeeer/india-geodata/issues/178) and [remaining geometry work](https://github.com/yashveeeeeeer/india-geodata/issues/175).

## Source and rebuild

The [village](../villages/), [habitation](../habitations/) and [panchayat](../panchayats/) pages list the sources and CC0 terms. The original GitHub assets were updated on 8 March 2026. Their reference periods and initial local retrieval times are unverified. The repairs were checked on 17 December 2026 from local source files. Publication checks compared release names, IDs, sizes and SHA-256 values without fetching file contents again.

Use Python 3.12 with PyArrow 26.0.1, NumPy 2.5.5, Shapely 2.2.0, GEOS 3.14.1, pyproj 3.8.0 and DuckDB 2.0.1. The shared verification helpers also import orjson 3.13.0 and py7zr 1.1.4. Put the original files named in [layers.csv](layers.csv) in a separate directory. From the repository root, run the following with shell glob expansion or pass the source paths individually. The output directory must support hard links.

```bash
python scripts/rural_polygons.py cleaned originals/*.parquet
python scripts/verify_rural_polygons.py cleaned readback.csv originals/*.parquet
python -m unittest discover -s tests -p test_rural_polygons.py
```

Compare the report with [changes.csv](changes.csv) by file and source row. The scripts refuse an unexpected hash and do not replace existing files.
