# Electoral GIS downloads

The five result collections each include a GIS package. Constituency collections
contain winning candidates, parties and votes already joined to compatible
polygons. SAGE contains polling-station points, leading-candidate attributes and
all candidate votes linked by `station_id`.

Each ZIP includes GIS files, a README with source credits and component terms,
an audit, checksums and records that could not safely receive geometry. Original
source downloads remain available and unchanged.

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

State reorganisations require explicit handling. TCPD and in-rolls use successor
Andhra Pradesh and Telangana numbering from 2014; Bhavnani retains undivided
Andhra Pradesh numbering in 2014. The build preserves the source labels and
records the chosen boundary ID. Bhavnani's decimal election years are preserved.

Unverified earlier vintages, changed West Bengal assembly boundaries from 2016,
Assam assembly boundaries from 2023, missing shapes, unresolved names and
non-territorial Sangha are excluded from polygon joins. Exclusions are recorded
per contest. Lack of a join does not mean that the constituency did not exist.

Display-only areas are excluded. Invalid polygons are repaired in derived copies
with Shapely `make_valid`, retaining polygonal components. Source files are not
edited. Valid geometry does not establish positional or legal accuracy; these
community maps remain approximate.

## Result checks

Winners are the unique highest-vote candidate after excluding NOTA. Contests with
missing or negative candidate votes, a top-vote tie, duplicate top records,
nonpositive totals or a conflicting source rank do not receive a winner. The
unmatched table records the reason. Source candidates and vote values are
preserved in the original downloads.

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
Both are read back and checked with GeoPandas/GDAL for feature counts, valid
nonempty geometries, unique result IDs and EPSG:4326.

SAGE includes `polling-stations.gpkg`, `polling-stations.parquet`,
`candidate-votes.parquet` and `unlocated-stations.csv`. Every candidate row has
a matching station ID. Point locations are incomplete and may be approximate.

Collection-specific counts, errors, original file hashes and boundary credits
are in each collection's `gis-audit.json` and `GIS.md`. A successful audit does
not certify that all original election data or boundaries are error-free.

## Rebuild

Install `requirements-electoral-gis.txt`. Download the original result files
listed in each collection's manifest to `.cache/electoral-results/<collection>/`.
Download the boundary inputs from `docs/electoral/editions.json`. Create a JSON
object mapping the six build IDs above to their local paths; use the 2019
DataMeet Shapefile, the historical corrected Shapefile, and the catalog
GeoParquet files for the other editions. Shapefile sidecars must be present.

```text
python scripts/build-electoral-gis.py --inputs boundary-inputs.json
python scripts/build-sage-gis.py
python scripts/validate-electoral-gis.py
python scripts/package-electoral-gis.py
python scripts/generate-catalog.py
python -m unittest discover -s tests -p test_electoral_gis.py
```

The package step verifies every original download against its recorded SHA-256,
checks the ZIP integrity and updates the manifests and website catalog records.
Publish the five ZIPs and their manifest/checksums to the catalog's GIS release
before deploying the website links. Credits and reuse restrictions apply per
component; a CC0 results source does not change the licence of joined boundaries.
