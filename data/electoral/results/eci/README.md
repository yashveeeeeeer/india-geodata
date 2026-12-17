# Lok Sabha 2024 Results -- ECI / OGD

Official 2024 candidate votes for 542 parliamentary constituencies, preserved as an archived CSV, plus a separate extract of winning candidates, parties and margins. Surat’s uncontested result is excluded by the source.

[Choose files and download](https://yashveeeeeeer.github.io/india-geodata/electoral/results/#electoral-results-eci) · [Release](https://github.com/yashveeeeeeer/india-geodata/releases/tag/electoral-results-eci-2026-11-28) · [Metadata](metadata.json) · [File manifest](manifest.json) · [Checksums](SHA256SUMS)

## Coverage and geography

India -- 542 reported parliamentary constituencies, excluding Surat. 2024 Lok Sabha general election

The raw report identifies states and constituencies by name. Validate a name-to-code crosswalk against the 2024 parliamentary boundary edition before mapping. No coordinates or automatic join are supplied.

- Surat was uncontested and is absent; neither download represents all 543 seats.
- The archived CSV has 8,901 candidate/NOTA rows plus eight footer/blank records.
- The archive did not record the original ECI download URL. Its provenance records a 2025-08-23 in-rolls/wasted_votes snapshot and LF line endings; no claim of a fresh direct ECI download is made.
- The winners extract excludes NOTA, selects the highest candidate vote total per state and constituency, and computes the margin against the next candidate. It is a derivative, not an official ECI winners report.

## Files

| File | Format | Records | Size |
| --- | --- | ---: | ---: |
| [33-Constituency-Wise-Detailed-Result.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-results-eci-2026-11-28/33-Constituency-Wise-Detailed-Result.csv) | csv | 8909 | 1.0 MB |
| [eci-lok-sabha-2024-winners-542.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-results-eci-2026-11-28/eci-lok-sabha-2024-winners-542.csv) | csv | 542 | 49.3 KB |

## Credit and reuse

Election Commission of India, 2025, Constituency-wise Detailed Result during 2024, Open Government Data Platform India, updated 30/01/2025, https://www.data.gov.in/resource/constituency-wise-detailed-result-during-2024. Published under Government Open Data License – India: https://www.data.gov.in/Godl. CSV snapshot archived by in-rolls; the winners extract is an India Geodata derivative.

Government Open Data License – India (GODL-India), as published for datasets on the OGD Platform under NDSAP. Retain the ECI/OGD attribution and licence link, identify changes, avoid misleading presentation and do not imply endorsement. No warranty. The source statistical report is for academic and research use; statutory returns remain authoritative.

See [sources](SOURCES.md) and [terms](TERMS.md). Checked 2026-11-28.

## GIS download

[Download the GIS package](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-gis-2026-11-28/eci-electoral-gis.zip) (3.3 MB). 542 reported constituencies mapped. Surat's uncontested result is absent from this source. Community boundaries are approximate.

See [GIS usage, processing and component credits](GIS.md) and the [audit](gis-audit.json).

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/electoral-results-eci/)
