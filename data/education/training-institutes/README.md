# Industrial Training Institutes and Annual Grades

Grades for 15,301 institute codes across four academic years. The location file contains 13,202 distinct points for Industrial Training Institutes.

[Dataset page](https://yashveeeeeeer.github.io/india-geodata/datasets/education-training-institutes/)

## Downloads

Raw links open the original files on the publisher's website. The file raw-sources.csv lists their URLs, sizes and SHA-256 checksums. Cleaned downloads are on GitHub. The raw institute locations are also on GitHub.

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [cleaned-institutes.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-training-institutes-2026-12/cleaned-institutes.gpkg.zip) | 13,202 | GeoPackage · ZIP | 810 KB |
| [cleaned-institutes.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-training-institutes-2026-12/cleaned-institutes.parquet) | 13,202 | GeoParquet | 485 KB |
| [cleaned-iti-directory.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-training-institutes-2026-12/cleaned-iti-directory.csv) | 14,331 | CSV | 1.2 MB |
| [cleaned-iti-grades.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-training-institutes-2026-12/cleaned-iti-grades.csv) | 59,273 | CSV | 4.4 MB |
| [raw-grades-2023.pdf](https://dgt.gov.in/itigrading/img/GradingScoreofITIs2023-24.pdf) | Multiple tables | PDF | 2.1 MB |
| [raw-grades-2024.pdf](https://dgt.gov.in/sites/default/files/2024-08/Circular%20for%20Grading%20Scores%20for%20ITIs%20dated%2009-08-2024_0.pdf) | Multiple tables | PDF | 1.4 MB |
| [raw-grades-2025.pdf](https://www.dgt.gov.in/sites/default/files/2025-07/Circular-Publication-of-Scores-dated-17th-July-2025.pdf) | Multiple tables | PDF | 6.8 MB |
| [raw-grades-2026.pdf](https://dgt.gov.in/sites/default/files/2026-06/Final-Circular-PublicationofScores-ITI-2026-27_0.pdf) | Multiple tables | PDF | 1.2 MB |
| [raw-institutes.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-training-institutes-2026-12/raw-institutes.parquet) | 14,331 | GeoParquet | 1.5 MB |
| [raw-sources.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-training-institutes-2026-12/raw-sources.csv) | 4 | CSV | 948 B |

## Reading the data

Join the grades, directory and map on iti_code as text. The grade table contains 59,273 institute-year records. A blank score with not_generated set to true corresponds to NG in the report. A missing year means the institute was absent from that edition. The numbered parameters follow the annual DGT methodology. Check the weights before comparing years.

The directory has 14,331 entries. A code can appear in only one source. Locations describe one directory edition. Use years_listed to identify institutes with grade records and map_status to check exclusions. The map contains 12,465 of the 14,743 codes in the 2026-27 report.

## Checks

The serial numbers and eight component scores were checked against each report. The directory and reports both use G 32000622 with an internal space. The map excludes 641 entries at shared points, 477 district mismatches, four points without a unique district and seven outside the reference outline. The grade table retains 608 NG records.

[File sizes and SHA-256 checksums](metadata.json)

## Rebuild

Run the [publisher download script](../../../scripts/release_layers/publisher.py) with raw-sources.csv from this release. It checks each original against the recorded size and checksum.

```sh
python scripts/release_layers/publisher.py raw-sources.csv source
```

Also place raw-institutes.parquet and [LGD_Districts.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) in the same folder. From the repository root, run the [build script](../../../scripts/release_layers/training.py) with Python 3.12, GeoPandas, Shapely, PyArrow, NumPy, pandas and Pyogrio. The PDF tables use PyMuPDF.

```sh
python scripts/release_layers/training.py source output
```

## Sources

- [ITI grading reports](https://dgt.gov.in/itigrading/)
- [Grading methodology](https://dgt.gov.in/en/guidelines-grading?page=0)
- [BharatMaps institute locations](https://github.com/ramSeraph/indian_facilities/releases/tag/education)
- [LGD district boundaries](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin%2Fdistricts)
- [India outline](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/country)

## Terms

Grades from the Directorate General of Training, Ministry of Skill Development and Entrepreneurship. Reports link to DGT. Gram Manchitra locations via BharatMaps and Indian Open Maps retain their source terms. Boundary checks use LGD, Survey of India and DataMeet.

[Reuse terms](https://dgt.gov.in/en/copyright-policy-0)
