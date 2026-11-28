# Electoral GIS downloads

The five result collections each include a GIS package. Constituency collections
contain winning candidates, parties and votes already joined to compatible
polygons. SAGE contains polling-station points, leading-candidate attributes and
all candidate votes linked by `station_id`.

Each ZIP includes GIS files, a README with source credits and component terms,
an audit, checksums and records that could not safely receive geometry. Original
source downloads remain available and unchanged.

TCPD and Bhavnani also offer a complete contest CSV under **CSV results**.
Every source contest is retained, including those without polygons. Verified
winner fields are preserved; unresolved winner fields remain blank and carry
a reason. `geometry_status` records `verified_polygon`, `not_available` or
`not_applicable_nonterritorial`. `boundary_id` links available geometry to the
GIS package. The CSV is a contest summary; original candidate-level downloads
remain separate. Missing historical polygons do not block CSV publication.

## Boundary matching

The build requires a unique boundary key, an eligible edition and an agreeing
constituency name. It normalizes case, punctuation and reservation suffixes and
uses an explicit list of reviewed spelling variants. It does not use fuzzy
matching or geocode constituency names to points.

The boundary inputs are the existing catalog editions:

| Build ID | Catalog edition | Use |
| --- | --- | --- |
| pc-2024 | india-pc-2024 | 2024 parliamentary results and later polls |
| pc-2019 | datameet-pc | Post-2008 parliamentary results before the 2024 changes |
| ac-2014 | susewind-ac | Compatible post-2008 assembly results |
| ac-pre2008 | pre2008-ac | Compatible third-delimitation assembly results |
| ac-jk2022 | jk-ac-2022 | Jammu & Kashmir assembly results from 2024 |
| ac-sikkim2024 | sikkim-ac-2024 | Sikkim territorial assembly results from 2024 |
| ac-datameet | datameet-ac | Reviewed missing post-2008 assembly seats only |
| pc-wb2014 | susewind-pc | West Bengal PCs 1, 2 and 3 before the 2016 enclave adjustment |
| pc-pre2008 | pre2008-pc-reconstructed | 338 reconstructed PCs across 16 states, for 1977-2008 elections |
| pc-pre2000 | pre2000-pc-reconstructed | 174 reconstructed PCs in undivided Bihar, MP and UP, for 1977-1999 |
| pc-post2000 | post2000-pc-reconstructed | 174 reconstructed PCs in five successor states, for 2001-2008 |
| ac-assam2023 | eci-2026-assam | Assam 2026 AC results with delimitation ID 5; 2023 framework |
| ac-wb2016 | eci-2026-west_bengal | Current reference for West Bengal ACs 1, 5, 6, 7, 8 and 9 from 2016 |

State reorganisations require explicit handling. TCPD assembly records use
successor Andhra Pradesh numbering from 2014, while its parliamentary archive
retains undivided numbering through the 2014 general election and subsequent
by-elections before 2019. Bhavnani retains undivided Andhra Pradesh numbering
in 2014. Recent in-rolls records use successor-state numbering. The build preserves the source labels and
records the chosen boundary ID. Bhavnani's decimal election years are preserved.

The 2000 state reorganisation schedules support historical assembly joins for
Bihar/Jharkhand, Madhya Pradesh/Chhattisgarh and retained Uttar Pradesh seats.
Original state labels and seat numbers remain in the result attributes. The
numbered boundary must also have an agreeing name; transferred seats reordered
within a successor state require a unique agreeing name in that state's map.
The 22 transferred Uttar Pradesh hill seats are not joined to the later
70-seat Uttarakhand map.

The historical PC edition dissolves 2,584 assembly polygons using the reviewed
ECI 1976 composition, bypassing 248 incorrect or missing source parent-PC numbers.
The composition CSV, source hashes, name evidence and research-use terms are in
[the boundary source review](BOUNDARY_SOURCES.md). The 1981 Nandurbar by-election
has a row-specific boundary-key correction from 51 to 15; original result
attributes remain unchanged. This does not permit general matching by name
when seat codes disagree.

Two additional parliamentary editions handle the 2000 state reorganisations,
including changed membership rather than just renamed states or seat numbers.
The reviewed assembly identity crosswalk and ten additional official spelling
checks also recover compatible assembly joins. See
[historical reorganisation evidence](HISTORICAL_REORGANISATION.md) for composition,
period limits, source terms and remaining exclusions.

`verified-joins.csv` records exceptions for blank or conflicting names. An
independently compiled archive must agree on state, year, level, seat number,
candidate and votes, and must already pass the boundary name check. The
exception can only use that same numbered boundary. Both original source rows
are independently verified before publication. No correction to a name alone
can override a conflicting seat code or boundary edition.

Unverified earlier vintages, incompatible delimitation IDs, missing shapes, unresolved names and
non-territorial Sangha are excluded from polygon joins. Sangha results are retained
in `nonterritorial-results.csv` and the `nonterritorial_results` GeoPackage attribute
table, separately from unmatched territorial contests. The official source confirms
that Sangha has no geographical boundary; see [its representation](SANGHA.md).
Other exclusions are recorded per contest. Lack of a join does not mean that
the constituency did not exist.
The five Assam by-elections of November 2024 retain their old boundaries, as
specified by ECI/PN/150/2024. DataMeet fills reviewed missing Susewind polygons
only; matching multipart features are dissolved by state and seat number.

The Dadra and Nagar Haveli parliamentary boundary retains its 2008 extent after
the UT merger, confirmed by ECI's 16 March 2024 schedule, section 17(A).
Successor seat 2 in the 2021 by-election therefore links to the existing
DataMeet predecessor seat 1, with its constituency name independently checked.
The source state and seat codes are preserved. See the
[current CSV and polygon review](CSV_AND_GIS_REVIEW.md).

Display-only areas are excluded. Invalid polygons are repaired in derived copies
with Shapely `make_valid`, retaining polygonal components. Source files are not
edited. Valid geometry does not establish positional or legal accuracy; these
community maps remain approximate.

## Result checks

Winners are the unique highest-vote candidate after excluding NOTA. Contests with
missing or negative candidate votes, a top-vote tie, duplicate top records,
nonpositive totals or a conflicting source rank ordinarily do not receive a
winner. Source-declared and individually verified unopposed outcomes are retained
with `result_status=unopposed`, preserving the original missing or zero votes.
Andipatti 2019 has one targeted correction: a date-string duplicate is excluded
from ranking and A. Maharajan's actual source row is retained, corroborated by
Parliament's September 2019 Journal. `result_status` and `result_note` identify
that correction. The unmatched table records unresolved outcomes. Source
candidates and vote values are preserved in the original downloads.

ECI and in-rolls both report 542 Lok Sabha constituencies in 2024. Their winner
names and vote totals agree. Surat's uncontested result is absent and is not
invented. The ECI GIS file consequently has 542 winner features.

SAGE links all six original location keys, including nullable components. Source
points are transformed from EPSG:3857 to EPSG:4326 and compared with the reported
latitude and longitude. Missing points are retained as unlocated records.
Candidate votes retain all source rows. Leading candidates exclude NOTA and are
blank for ambiguous or invalid vote records; they are not constituency winners.
Reported-total discrepancies remain flagged with `vote_total_matches`.

## Delivery and validation

Constituency GeoPackages contain `boundaries`, `results`, a spatial `winners`
view and an `unmatched` table where exclusions exist. `winners.parquet` is a
physical GeoParquet alternative containing the same joined features. The
GeoPackage view avoids repeating large polygons for every historical election.
`unresolved-results.parquet` and, when nonempty, the `unresolved_results`
GeoPackage layer retain verified geometry for contests without a verified winner.
Their candidate, party and votes fields remain blank; `source_row` identifies a
representative source record, not an elected candidate. They also remain in
`unmatched.csv`, which accounts for every contest excluded from `winners`.
Both are read back and checked with GeoPandas/GDAL for feature counts, valid
nonempty geometries, unique result IDs and EPSG:4326.

SAGE includes `polling-stations.gpkg`, `polling-stations.parquet`,
`candidate-votes.parquet` and `unlocated-stations.csv`. Every candidate row has
a matching station ID. Point locations are incomplete and may be approximate.

Collection-specific counts, errors, original file hashes and boundary credits
are in each collection's `gis-audit.json` and `GIS.md`. A successful audit does
not certify that all original election data or boundaries are error-free.

## Rebuild

`python scripts/build-electoral-csv.py --collections tcpd bhavnani` rebuilds
the complete contest CSVs from verified GIS packages and checks every source
contest and result value. Packaging runs this check automatically and provides
both a standalone CSV and `results.csv` inside the GIS ZIP.

Install `requirements-electoral-gis.txt`. Download the original result files
listed in each collection's manifest to `.cache/electoral-results/<collection>/`.
Download the boundary inputs from `docs/electoral/editions.json`. Create a JSON
object mapping the build IDs above to their local paths; use the 2019
DataMeet Shapefile, the historical corrected Shapefile, and the catalog
GeoParquet files for the other editions. `ac-datameet` uses the repository's
`data/electoral/assembly-constituencies/national/India_AC.shp`;
`pc-wb2014` uses the full Susewind 2014 parliamentary GeoParquet and selects
only the three affected seats. Shapefile sidecars must be present.
For `pc-pre2008`, download the reconstructed GeoParquet from the boundary catalog
or rebuild it using `build-historical-pc.py` and the pinned historical assembly
Shapefile. The reconstruction is limited to the 16 states in its provenance.
For `pc-pre2000` and `pc-post2000`, use the additional catalog GeoParquet files
or rebuild them with `build-reorganisation-pc.py` and the same pinned assembly
Shapefile. Their separate period gates protect the 2000 reorganisation changes.
The two recent assembly references use repaired GeoParquet files prepared by
`prepare-recent-electoral-boundaries.py`. Its provenance pins the mirrored
originals and records the official rosters, spelling reviews and source terms.
The [recent assembly review](RECENT_ASSEMBLY.md) explains their join scope.

```text
python scripts/build-electoral-gis.py --inputs boundary-inputs.json
python scripts/build-sage-gis.py
python scripts/validate-electoral-gis.py
python scripts/package-electoral-gis.py
python scripts/generate-catalog.py
python -m unittest discover -s tests -p test_electoral_gis.py
```

To regenerate the cross-archive name evidence from the original sources, run
`python scripts/review-electoral-joins.py --inputs boundary-inputs.json` before
the GIS build. See [the join review](JOIN_REVIEW.md) for exact changes, remaining
gaps and the official source documents used to resolve them.

The package step verifies every original download against its recorded SHA-256,
checks the ZIP integrity and updates the manifests and website catalog records.
Publish the five ZIPs and their manifest/checksums to the catalog's GIS release
before deploying the website links. Credits and reuse restrictions apply per
component; a CC0 results source does not change the licence of joined boundaries.
