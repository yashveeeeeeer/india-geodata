# Lok Sabha 2024 Results -- ECI / OGD -- GIS download

Winning candidates, parties and votes attached to constituency polygons. Includes GeoPackage and GeoParquet files in WGS 84 (EPSG:4326).

542 reported constituencies mapped. Surat's uncontested result is absent from this source. Community boundaries are approximate.

## Use the data

Open election-results.gpkg and choose the winners layer. It is a registered spatial view joining results to boundaries by boundary_id, tested with GDAL. winners.parquet provides the same joined features as a GeoParquet file. Filter by level (AC or PC), year, state and source_file before mapping one election.

The boundaries layer stores each geometry once. The results table retains source_file and source_row (one-based data row, excluding a CSV header) for traceability. Boundary IDs are edition-specific, not stable constituency identifiers across delimitation. unmatched.csv retains every excluded contest and its reason. Bhavnani decimal election years are preserved, including 2005.1.

Winners exclude NOTA. Ties, missing or negative candidate votes, zero-vote contests, and inconsistent source ranks are not assigned a winner. Uncontested outcomes absent from the original table are not fabricated. These are research maps, not certified legal or survey boundaries.

## Credits and reuse

Election Commission of India, 2025, Constituency-wise Detailed Result during 2024, Open Government Data Platform India, updated 30/01/2025, https://www.data.gov.in/resource/constituency-wise-detailed-result-during-2024. Published under Government Open Data License – India: https://www.data.gov.in/Godl. CSV snapshot archived by in-rolls; the winners extract is an India Geodata derivative.

Government Open Data License – India (GODL-India), as published for datasets on the OGD Platform under NDSAP. Retain the ECI/OGD attribution and licence link, identify changes, avoid misleading presentation and do not imply endorsement. No warranty. The source statistical report is for academic and research use; statutory returns remain authoritative. Joined boundaries retain their own attribution, share-alike and research/non-commercial terms, as applicable. See GIS.md for component credits and licences.

- pc-2024: https://github.com/shijithpk/2024_maps_supplement/tree/ea7b72fc761815bfd2392b19793d5af2deb52455
  Terms: DataMeet CC BY-SA 2.5 India base + Unlicense supplements (https://github.com/shijithpk/2024_maps_supplement/blob/ea7b72fc761815bfd2392b19793d5af2deb52455/LICENSE).
- Parliamentary geometry: DataMeet Trust. The 2024 edition includes shijithpk / 2024_maps_supplement updates for Assam and Jammu & Kashmir.

Result attributes and boundary components retain their respective source terms. No blanket licence is asserted for this collection. The GeoPackage keeps the boundary and result tables separate; source restrictions on results do not remove rights granted for the boundary components.

## Processing and validation

State and seat codes must agree with reviewed constituency names and a compatible boundary edition. Matching does not use fuzzy names or point geocoding. Display-only regions and non-territorial Sangha are excluded from polygon joins. Invalid polygon inputs are repaired with make_valid and polygonal components retained. Original downloads are unchanged.

See audit.json for source hashes, counts and excluded records, and source-metadata.json for complete result citations and original download links. Build scripts and methodology: https://github.com/yashveeeeeeer/india-geodata/blob/main/data/electoral/results/GIS.md.
