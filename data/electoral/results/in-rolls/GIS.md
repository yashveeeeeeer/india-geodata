# Recent Election Results -- in-rolls -- GIS download

Winning candidates, parties and votes attached to constituency polygons. Includes GeoPackage and GeoParquet files in WGS 84 (EPSG:4326).

3,491 of 3,491 territorial contests mapped. 1 non-territorial Sangha result included separately. Community boundaries are approximate.

## Use the data

Open election-results.gpkg and choose the winners layer. It is a registered spatial view joining results to boundaries by boundary_id, tested with GDAL. winners.parquet provides the same joined features as a GeoParquet file. Filter by level (AC or PC), year, state and source_file before mapping one election.

The boundaries layer stores each geometry once. The results table retains source_file and source_row (one-based data row, excluding a CSV header) for traceability. Boundary IDs are edition-specific, not stable constituency identifiers across delimitation. unmatched.csv retains unresolved territorial contests and their reasons. Where its boundary is verified, an unresolved contest also appears in unresolved-results.parquet and the unresolved_results GeoPackage layer, with candidate, party and votes blank. Bhavnani decimal election years are preserved, including 2005.1.

Winners exclude NOTA. Ambiguous votes or ranks remain unresolved. Source-declared or individually verified uncontested outcomes have result_status=unopposed; their original missing or zero vote values are preserved. A targeted correction for the duplicate date-string candidate in Andipatti 2019 retains the genuine candidate row, with result_status=verified_source_correction. Missing outcomes are not invented. Cross-archive name evidence is in verified-joins.csv; both original and boundary names are retained. These are research maps, not certified legal or survey boundaries.

Sangha has no geographical boundary, as confirmed by the Chief Electoral Officer, Sikkim. Its results are retained in the nonterritorial_results GeoPackage attribute table and nonterritorial-results.csv, with geometry_status=not_applicable_nonterritorial and no boundary_id. They are counted separately from missing boundaries. See SANGHA.md and sangha-provenance.json for the official evidence. No state polygon, monastery footprint or point is substituted for this electorate.

## Credits and reuse

Election Commission of India; in-rolls, eci_results, revision c4d63a03323898c9471bac982ab773448caadd59. Ananay Agarwal, Neelesh Agrawal, Saloni Bhogale, Sudheendra Hangal, Francesca Refsum Jensenius, Mohit Kumar, Chinmay Narayan, Basim U Nissa, Priyamvada Trivedi, and Gilles Verniers. 2021. TCPD Indian Elections Data v2.0. Trivedi Centre for Political Data, Ashoka University. Also cite TCPD Political Parties of India Dataset (TCPD-PPI), 1962–2021.

The compiler licenses its code under MIT, not the combined data. Retain ECI attribution and TCPD citations. TCPD-derived party labels and seat facts carry TCPD non-commercial terms. No endorsement is implied. Check the linked source terms before commercial use. Joined boundaries retain their own attribution, share-alike and research/non-commercial terms, as applicable. See GIS.md for component credits and licences.

- ac-2014: https://doi.org/10.4119/unibi/2674065
  Terms: CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/).
- ac-assam2023: https://github.com/saisantoshv3/assemnbly_gis_files/tree/730263a08afa3cf7a0cd12db68bcddc90aefcc03
  Terms: Data licence not specified by the mirror; original source terms apply (https://github.com/yashveeeeeeer/india-geodata/blob/main/data/electoral/results/RECENT_ASSEMBLY.md#credits-and-source-terms).
- ac-datameet: https://github.com/datameet/maps/tree/master/assembly-constituencies
  Terms: CC BY 2.5 India (https://creativecommons.org/licenses/by/2.5/in/).
- ac-jk2022: https://github.com/shijithpk/2024_maps_supplement/tree/ea7b72fc761815bfd2392b19793d5af2deb52455
  Terms: Unlicense (Shijith P. K.) (https://github.com/shijithpk/2024_maps_supplement/blob/ea7b72fc761815bfd2392b19793d5af2deb52455/LICENSE).
- ac-sikkim2024: https://github.com/shijithpk/2024_maps_supplement/tree/ea7b72fc761815bfd2392b19793d5af2deb52455
  Terms: Unlicense (Shijith P. K.) (https://github.com/shijithpk/2024_maps_supplement/blob/ea7b72fc761815bfd2392b19793d5af2deb52455/LICENSE).
- ac-wb2016: https://github.com/saisantoshv3/assemnbly_gis_files/tree/730263a08afa3cf7a0cd12db68bcddc90aefcc03
  Terms: Data licence not specified by the mirror; original source terms apply (https://github.com/yashveeeeeeer/india-geodata/blob/main/data/electoral/results/RECENT_ASSEMBLY.md#credits-and-source-terms).
- pc-2019: https://github.com/datameet/maps/tree/master/parliamentary-constituencies
  Terms: CC BY-SA 2.5 India (https://creativecommons.org/licenses/by-sa/2.5/in/).
- pc-2024: https://github.com/shijithpk/2024_maps_supplement/tree/ea7b72fc761815bfd2392b19793d5af2deb52455
  Terms: DataMeet CC BY-SA 2.5 India base + Unlicense supplements (https://github.com/shijithpk/2024_maps_supplement/blob/ea7b72fc761815bfd2392b19793d5af2deb52455/LICENSE).
- 2014 assembly geometry: Raphael Susewind (2014), GIS shapefiles for India’s parliamentary and assembly constituencies, DOI 10.4119/unibi/2674065. Converted by ramSeraph / indian_admin_boundaries; invalid polygons repaired in this derivative.
- Additional assembly geometry: DataMeet Trust, CC BY 2.5 India. Reviewed missing seats only; matching multipart features are dissolved.
- Recent Assam and West Bengal assembly references: Election Commission of India results maps, attributed and converted by saisantoshv3 / assemnbly_gis_files. The mirror does not specify a data licence; no CC or public-domain licence is asserted. Source links, immutable file hashes, official constituency evidence and limits of verification are in recent-ac-provenance.json. Assam uses the 2023 framework for 2026 results; the five November 2024 by-elections retain older geometry. West Bengal uses the 2026 map reference for the six affected post-2016 seats only. Invalid source polygons are repaired in these derivatives.
- Parliamentary geometry: DataMeet Trust. The 2024 edition includes shijithpk / 2024_maps_supplement updates for Assam and Jammu & Kashmir.

Result attributes and boundary components retain their respective source terms. No blanket licence is asserted for this collection. The GeoPackage keeps the boundary and result tables separate; source restrictions on results do not remove rights granted for the boundary components.

## Processing and validation

State and seat codes must agree with reviewed constituency names and a compatible boundary edition. Matching does not use fuzzy names or point geocoding. Display-only regions and non-territorial Sangha are excluded from polygon joins. Invalid polygon inputs are repaired with make_valid and polygonal components retained. Original downloads are unchanged.

See audit.json for source hashes, counts and excluded records, and source-metadata.json for complete result citations and original download links. Build scripts and methodology: https://github.com/yashveeeeeeer/india-geodata/blob/main/data/electoral/results/GIS.md.
