# Historical Election Results -- TCPD / Lok Dhaba -- GIS download

Winning candidates, parties and votes attached to constituency polygons. Includes GeoPackage and GeoParquet files in WGS 84 (EPSG:4326).

35,875 of 64,649 contests mapped. Unmatched contests and their reasons are included. Community boundaries are approximate.

## Use the data

Open election-results.gpkg and choose the winners layer. It is a registered spatial view joining results to boundaries by boundary_id, tested with GDAL. winners.parquet provides the same joined features as a GeoParquet file. Filter by level (AC or PC), year, state and source_file before mapping one election.

The boundaries layer stores each geometry once. The results table retains source_file and source_row (one-based data row, excluding a CSV header) for traceability. Boundary IDs are edition-specific, not stable constituency identifiers across delimitation. unmatched.csv retains every excluded contest and its reason. Bhavnani decimal election years are preserved, including 2005.1.

Winners exclude NOTA. Ties, missing or negative candidate votes, zero-vote contests, and inconsistent source ranks are not assigned a winner. Uncontested outcomes absent from the original table are not fabricated. These are research maps, not certified legal or survey boundaries.

## Credits and reuse

Ananay Agarwal, Neelesh Agrawal, Saloni Bhogale, Sudheendra Hangal, Francesca Refsum Jensenius, Mohit Kumar, Chinmay Narayan, Basim U Nissa, Priyamvada Trivedi, and Gilles Verniers. 2021. TCPD Indian Elections Data v2.0. Trivedi Centre for Political Data, Ashoka University. Codebook: the same authors, 2021, TCPD Indian Election Data Codebook v2.0. Archive revision a194c0681699582e31f2760796ccf89278979660.

TCPD permits free non-commercial downloading, display and inclusion in other products with the required data and codebook citations. Do not imply endorsement or use TCPD trademarks. The data is supplied without warranty; use acknowledges TCPD terms. This is a source-specific agreement, not a Creative Commons licence. Joined boundaries retain their own attribution, share-alike and research/non-commercial terms, as applicable. See GIS.md for component credits and licences.

- ac-2014: https://doi.org/10.4119/unibi/2674065
  Terms: CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/).
- ac-pre2008: https://uva.theopenscholar.com/sandip-sukhtankar/data
  Terms: Research use with credit to Sandip Sukhtankar and Manasa Patnam (https://uva.theopenscholar.com/sandip-sukhtankar/data).
- pc-2019: https://github.com/datameet/maps/tree/master/parliamentary-constituencies
  Terms: CC BY-SA 2.5 India (https://creativecommons.org/licenses/by-sa/2.5/in/).
- Historical assembly geometry: credit Sandip Sukhtankar and Manasa Patnam; research reuse only.
- 2014 assembly geometry: Raphael Susewind (2014), GIS shapefiles for India’s parliamentary and assembly constituencies, DOI 10.4119/unibi/2674065. Converted by ramSeraph / indian_admin_boundaries; invalid polygons repaired in this derivative.
- Parliamentary geometry: DataMeet Trust.

Result attributes and boundary components retain their respective source terms. No blanket licence is asserted for this collection. The GeoPackage keeps the boundary and result tables separate; source restrictions on results do not remove rights granted for the boundary components.

## Processing and validation

State and seat codes must agree with reviewed constituency names and a compatible boundary edition. Matching does not use fuzzy names or point geocoding. Display-only regions and non-territorial Sangha are excluded from polygon joins. Invalid polygon inputs are repaired with make_valid and polygonal components retained. Original downloads are unchanged.

See audit.json for source hashes, counts and excluded records, and source-metadata.json for complete result citations and original download links. Build scripts and methodology: https://github.com/yashveeeeeeer/india-geodata/blob/main/data/electoral/results/GIS.md.
