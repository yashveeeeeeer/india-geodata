# Historical Election Results -- TCPD / Lok Dhaba

Historical Lok Sabha and assembly candidate results from the June 2023 TCPD archive, including parties, votes, positions and election identifiers. Parliamentary observations span 1962–2021; assembly observations span 1961–2023.

[Choose files and download](https://yashveeeeeeer.github.io/india-geodata/electoral/results/#electoral-results-tcpd) · [Release](https://github.com/yashveeeeeeer/india-geodata/releases/tag/electoral-results-tcpd-2026-11-28) · [Metadata](metadata.json) · [File manifest](manifest.json) · [Checksums](SHA256SUMS)

## Coverage and geography

India; historical state/UT names and source coverage. GE observations 1962–2021 (general elections through 2019); AE observations 1961–2023

Use State_Name, Assembly_No, Constituency_No, Year, Poll_No and DelimID. Historical constituency boundaries and state names change; an election-year boundary crosswalk is required.

- The archive is a June 2023 snapshot, not a current live feed.
- Parliamentary records after 2019 are by-elections; not a 2021 general election.
- Some assembly observations date to 1961. Preserve the recorded election year.
- Candidate-level records include NOTA where present; Position=1 should be interpreted with the source codebook.

## Files

| File | Format | Records | Size |
| --- | --- | ---: | ---: |
| [All_States_GE.csv.gz](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-results-tcpd-2026-11-28/All_States_GE.csv.gz) | csv.gz | 91669 | 3.1 MB |
| [All_States_AE.csv.gz](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-results-tcpd-2026-11-28/All_States_AE.csv.gz) | csv.gz | 483565 | 16.4 MB |

## Credit and reuse

Ananay Agarwal, Neelesh Agrawal, Saloni Bhogale, Sudheendra Hangal, Francesca Refsum Jensenius, Mohit Kumar, Chinmay Narayan, Basim U Nissa, Priyamvada Trivedi, and Gilles Verniers. 2021. TCPD Indian Elections Data v2.0. Trivedi Centre for Political Data, Ashoka University. Codebook: the same authors, 2021, TCPD Indian Election Data Codebook v2.0. Archive revision a194c0681699582e31f2760796ccf89278979660.

TCPD permits free non-commercial downloading, display and inclusion in other products with the required data and codebook citations. Do not imply endorsement or use TCPD trademarks. The data is supplied without warranty; use acknowledges TCPD terms. This is a source-specific agreement, not a Creative Commons licence.

See [sources](SOURCES.md) and [terms](TERMS.md). Checked 2026-11-28.

## GIS download

[Download the GIS package](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-gis-2026-11-29-v7/tcpd-electoral-gis.zip) (256.1 MB). 48,301 of 64,640 territorial contests mapped. 9 non-territorial Sangha results included separately. Community boundaries are approximate.

See [GIS usage, processing and component credits](GIS.md) and the [audit](gis-audit.json).

[Download all election contests as CSV](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral-gis-2026-11-29-v7/tcpd-election-results.csv) (12.4 MB). Includes all 64,649 contests, with result and geometry statuses.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/electoral-results-tcpd/)
