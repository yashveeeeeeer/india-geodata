# Historical Election Results -- TCPD / Lok Dhaba -- GIS download

Winning candidates, parties and votes attached to constituency polygons. Includes GeoPackage and GeoParquet files in WGS 84 (EPSG:4326).

48,301 of 64,640 territorial contests mapped. 9 non-territorial Sangha results included separately. Community boundaries are approximate.

## Use the data

Open election-results.gpkg and choose the winners layer. It is a registered spatial view joining results to boundaries by boundary_id, tested with GDAL. winners.parquet provides the same joined features as a GeoParquet file. Filter by level (AC or PC), year, state and source_file before mapping one election.

The boundaries layer stores each geometry once. The results table retains source_file and source_row (one-based data row, excluding a CSV header) for traceability. Boundary IDs are edition-specific, not stable constituency identifiers across delimitation. unmatched.csv retains unresolved territorial contests and their reasons. Where its boundary is verified, an unresolved contest also appears in unresolved-results.parquet and the unresolved_results GeoPackage layer, with candidate, party and votes blank. Bhavnani decimal election years are preserved, including 2005.1.

Winners exclude NOTA. Ambiguous votes or ranks remain unresolved. Source-declared or individually verified uncontested outcomes have result_status=unopposed; their original missing or zero vote values are preserved. A targeted correction for the duplicate date-string candidate in Andipatti 2019 retains the genuine candidate row, with result_status=verified_source_correction. Missing outcomes are not invented. Cross-archive name evidence is in verified-joins.csv; both original and boundary names are retained. These are research maps, not certified legal or survey boundaries.

Sangha has no geographical boundary, as confirmed by the Chief Electoral Officer, Sikkim. Its results are retained in the nonterritorial_results GeoPackage attribute table and nonterritorial-results.csv, with geometry_status=not_applicable_nonterritorial and no boundary_id. They are counted separately from missing boundaries. See SANGHA.md and sangha-provenance.json for the official evidence. No state polygon, monastery footprint or point is substituted for this electorate.

results.csv contains every constituency-election contest in this archive, including mapped winners, unresolved outcomes, missing boundaries and non-territorial Sangha. It is also offered as a separate CSV download. geometry_status distinguishes verified_polygon, not_available and not_applicable_nonterritorial. A verified polygon does not imply a verified winner: check result_status and result_issue. boundary_id links available geometry to this package. Original candidate-level files remain available separately; the CSV is a derived contest summary. Historical source state labels and fractional election years are preserved. See csv-audit.json for the source accounting and CSV checks.

## Credits and reuse

Ananay Agarwal, Neelesh Agrawal, Saloni Bhogale, Sudheendra Hangal, Francesca Refsum Jensenius, Mohit Kumar, Chinmay Narayan, Basim U Nissa, Priyamvada Trivedi, and Gilles Verniers. 2021. TCPD Indian Elections Data v2.0. Trivedi Centre for Political Data, Ashoka University. Codebook: the same authors, 2021, TCPD Indian Election Data Codebook v2.0. Archive revision a194c0681699582e31f2760796ccf89278979660.

TCPD permits free non-commercial downloading, display and inclusion in other products with the required data and codebook citations. Do not imply endorsement or use TCPD trademarks. The data is supplied without warranty; use acknowledges TCPD terms. This is a source-specific agreement, not a Creative Commons licence. Joined boundaries retain their own attribution, share-alike and research/non-commercial terms, as applicable. See GIS.md for component credits and licences.

- ac-2014: https://doi.org/10.4119/unibi/2674065
  Terms: CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/).
- ac-datameet: https://github.com/datameet/maps/tree/master/assembly-constituencies
  Terms: CC BY 2.5 India (https://creativecommons.org/licenses/by/2.5/in/).
- ac-pre2008: https://uva.theopenscholar.com/sandip-sukhtankar/data
  Terms: Research use with credit to Sandip Sukhtankar and Manasa Patnam (https://uva.theopenscholar.com/sandip-sukhtankar/data).
- ac-wb2016: https://github.com/saisantoshv3/assemnbly_gis_files/tree/730263a08afa3cf7a0cd12db68bcddc90aefcc03
  Terms: Data licence not specified by the mirror; original source terms apply (https://github.com/yashveeeeeeer/india-geodata/blob/main/data/electoral/results/RECENT_ASSEMBLY.md#credits-and-source-terms).
- pc-2019: https://github.com/datameet/maps/tree/master/parliamentary-constituencies
  Terms: CC BY-SA 2.5 India (https://creativecommons.org/licenses/by-sa/2.5/in/).
- pc-post2000: https://github.com/yashveeeeeeer/india-geodata/blob/main/data/electoral/results/HISTORICAL_REORGANISATION.md
  Terms: Research use with attribution; share improvements (https://uva.theopenscholar.com/sandip-sukhtankar/data).
- pc-pre2000: https://github.com/yashveeeeeeer/india-geodata/blob/main/data/electoral/results/HISTORICAL_REORGANISATION.md
  Terms: Research use with attribution; share improvements (https://uva.theopenscholar.com/sandip-sukhtankar/data).
- pc-pre2008: https://github.com/yashveeeeeeer/india-geodata/blob/main/data/electoral/results/BOUNDARY_SOURCES.md
  Terms: Research use with credit to Sandip Sukhtankar and Manasa Patnam (https://uva.theopenscholar.com/sandip-sukhtankar/data).
- pc-wb2014: https://doi.org/10.4119/unibi/2674065
  Terms: CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/).
- Cross-archive verification: Bhavnani, Rikhil R., 2014, India National and State Election Dataset, https://doi.org/10.7910/DVN/26526, Harvard Dataverse, V4.
  Terms: The Harvard Dataverse V4 deposit declares CC0 1.0. Retain the author citation and dataset DOI as requested by Dataverse community norms. Original Stata and PDF bytes are unchanged; only the download filenames have been shortened.
- Historical assembly geometry: credit Sandip Sukhtankar and Manasa Patnam; research reuse only.
- Historical parliamentary geometry: reconstructed from Sandip Sukhtankar and Manasa Patnam assembly polygons using ECI's 1976 constituency composition. Research reuse with attribution; the author requests sharing improvements. The reconstruction covers 338 seats in 16 states and retains the approximate source geometry. See historical-pc-provenance.json and historical-pc-composition.csv in this download.
- Additional historical parliamentary geometry: Sandip Sukhtankar and Manasa Patnam assembly polygons, reconstructed with ECI 1976 membership and the Bihar, Madhya Pradesh and Uttar Pradesh Reorganisation Acts, 2000. Separate editions contain 174 seats for 1977-1999 and 174 for 2001-2008. Research use with attribution; share improvements. Composition, crosswalks, official spelling evidence and limitations are included in HISTORICAL_REORGANISATION.md and its companion files.
- 2014 assembly geometry: Raphael Susewind (2014), GIS shapefiles for India’s parliamentary and assembly constituencies, DOI 10.4119/unibi/2674065. Converted by ramSeraph / indian_admin_boundaries; invalid polygons repaired in this derivative.
- Additional assembly geometry: DataMeet Trust, CC BY 2.5 India. Reviewed missing seats only; matching multipart features are dissolved.
- Recent Assam and West Bengal assembly references: Election Commission of India results maps, attributed and converted by saisantoshv3 / assemnbly_gis_files. The mirror does not specify a data licence; no CC or public-domain licence is asserted. Source links, immutable file hashes, official constituency evidence and limits of verification are in recent-ac-provenance.json. Assam uses the 2023 framework for 2026 results; the five November 2024 by-elections retain older geometry. West Bengal uses the 2026 map reference for the six affected post-2016 seats only. Invalid source polygons are repaired in these derivatives.
- Pre-enclave-transfer parliamentary geometry for West Bengal seats 1, 2 and 3: Raphael Susewind (2014), DOI 10.4119/unibi/2674065; CC BY-NC-SA 4.0.
- Parliamentary geometry: DataMeet Trust.
- Retained Dadra and Nagar Haveli parliamentary extent: ECI confirms the 2008 boundary framework continues after the UT merger in its 16 March 2024 election schedule, section 17(A): https://www.pib.gov.in/PressReleasePage.aspx?PRID=2015227 . The 2021 successor seat 2 links to the existing DataMeet predecessor seat 1 after name verification. Original result codes remain unchanged.

Result attributes and boundary components retain their respective source terms. No blanket licence is asserted for this collection. The GeoPackage keeps the boundary and result tables separate; source restrictions on results do not remove rights granted for the boundary components.

## Processing and validation

State and seat codes must agree with reviewed constituency names and a compatible boundary edition. Matching does not use fuzzy names or point geocoding. Display-only regions and non-territorial Sangha are excluded from polygon joins. Invalid polygon inputs are repaired with make_valid and polygonal components retained. Original downloads are unchanged.

See audit.json for source hashes, counts and excluded records, and source-metadata.json for complete result citations and original download links. Build scripts and methodology: https://github.com/yashveeeeeeer/india-geodata/blob/main/data/electoral/results/GIS.md.
