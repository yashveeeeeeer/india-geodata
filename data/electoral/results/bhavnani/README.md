# Historical Election Results -- Bhavnani, 1977–2015

Candidate-level results for India's national and state legislatures from the India National and State Election Dataset. Includes separate national and state files with documentation.

[Choose files and download](https://yashveeeeeeer.github.io/india-geodata/electoral/results/#electoral-results-bhavnani) · [Release](https://github.com/yashveeeeeeer/india-geodata/releases/tag/electoral-results-bhavnani-2026-11-28) · [Metadata](metadata.json) · [File manifest](manifest.json) · [Checksums](SHA256SUMS)

## Coverage and geography

India; see file-specific coverage. 1977–2015 (dataset-level coverage; inspect per-file coverage)

Match st_name, year and pc_no or ac_no to the appropriate historical boundary edition. Retain fractional years for repeat elections and consult the codebook before identifying winners.

- National file v2 ends in 2014; state file v3 ends in 2015. By-elections are excluded.
- State v3 fixes duplicate records in 2009, 2012 and 2014. The publisher retains Tamil Nadu AC 118 duplicates in 1996 as present in the official source.
- Fractional election years, such as 2005.1, distinguish repeat elections. Do not round or merge them.
- No geometry or explicit winner flag is supplied; these are candidate-level records.

## Files

| File | Format | Records | Size |
| --- | --- | ---: | ---: |
| [bhavnani-national-v2.dta](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-results-bhavnani-2026-11-28/bhavnani-national-v2.dta) | dta | 73081 | 15.3 MB |
| [bhavnani-state-v3.dta](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-results-bhavnani-2026-11-28/bhavnani-state-v3.dta) | dta | 327294 | 69.3 MB |
| [bhavnani-codebook-v2.pdf](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-results-bhavnani-2026-11-28/bhavnani-codebook-v2.pdf) | pdf | -- | 71.5 KB |

## Credit and reuse

Bhavnani, Rikhil R., 2014, India National and State Election Dataset, https://doi.org/10.7910/DVN/26526, Harvard Dataverse, V4.

The Harvard Dataverse V4 deposit declares CC0 1.0. Retain the author citation and dataset DOI as requested by Dataverse community norms. Original Stata and PDF bytes are unchanged; only the download filenames have been shortened.

See [sources](SOURCES.md) and [terms](TERMS.md). Checked 2026-11-28.

## GIS download

[Download the GIS package](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-gis-2026-11-29-v7/bhavnani-electoral-gis.zip) (253.0 MB). 38,405 of 39,702 territorial contests mapped. 8 non-territorial Sangha results included separately. Community boundaries are approximate.

See [GIS usage, processing and component credits](GIS.md) and the [audit](gis-audit.json).

[Download all election contests as CSV](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-gis-2026-11-29-v7/bhavnani-election-results.csv) (7.7 MB). Includes all 39,710 contests, with result and geometry statuses.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/electoral-results-bhavnani/)
