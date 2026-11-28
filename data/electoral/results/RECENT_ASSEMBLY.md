# Assam and West Bengal assembly update

This update adds attributed ECI results-map references to the joined GIS
downloads and provides local GeoParquet and GeoJSON boundary downloads.
It follows the [historical boundary review](BOUNDARY_SOURCES.md).

This review records the v4 boundary update. The subsequent
[Sangha correction](SANGHA.md) retains non-territorial results separately from
unmatched territorial contests; the polygon counts below remain unchanged.

## Sources and scope

The geometry comes from the pinned
[saisantoshv3 / assemnbly_gis_files mirror](https://github.com/saisantoshv3/assemnbly_gis_files/tree/730263a08afa3cf7a0cd12db68bcddc90aefcc03).
Its author attributes the files to ECI's May 2026 results portal and documents
the JavaScript-to-GeoJSON conversion. Both primary JavaScript URLs returned 404
during this check, so the mirror could not be compared byte-for-byte with the
primary downloads. The original mirrored files are preserved without editing;
their hashes and direct links are in [the provenance](recent-ac-provenance.json).

- **Assam:** all 126 numbered source names agree with ECI's final 2023 papers,
  physical PDF pages 13-15. The [roster check](assam-2023-roster.csv) records
  each match. Joins require an assembly election from 2026 with delimitation
  ID 5. The five November 2024 by-elections keep the old boundaries identified
  by ECI/PN/150/2024.
- **West Bengal:** the 294-seat reference has unique state/seat keys. It supplies
  ACs 1, 5, 6, 7, 8 and 9 for results from 2016 onward under delimitation ID 4
  or with no supplied ID. ECI's final order of 15 March 2016 identifies those
  six seats as affected by the enclave transfer. The 2026 map is a current
  reference for those numbered constituencies; it is not a separately surveyed
  map of each earlier election. Other existing joins retain their geometry.

Official evidence:
[Assam final order](https://www.eci.gov.in/Documents/Delimitation/FinalOrderandNotification.pdf),
[Assam final papers](https://www.eci.gov.in/Documents/Delimitation/FINAL-PAPERS1-7.pdf),
and [ECI amendment-order archive](https://www.eci.gov.in/1599-amendment-orders).
The exact West Bengal order URL and document hashes are in the provenance.

## Source defects and handling

Twenty Assam input polygons are invalid. `make_valid` repairs them, retaining
polygonal components. All 126 Assam and 294 West Bengal output features are
valid, nonempty polygons in EPSG:4326. The [preparation audit](recent-ac-audit.json)
lists the repaired seats and output hashes. Original GeoJSON files remain
available separately in the release; default download buttons serve the
prepared, valid geometry.

Four Assam spelling variants require explicit, numbered exceptions:

| Seat | Source map and ECI roster | Result spelling |
| --- | --- | --- |
| 88 | DIBRUGRAH | DIBRUGARH |
| 109 | HOWARGHAT (ST) | HOWRAGHAT |
| 117 | BARKHOLA | BORKHOLA |
| 126 | RAM KRISHANA NAGAR (SC) | RAM KRISHNA NAGAR |

These exceptions apply only to the corresponding numbered Assam boundary in
the new edition. Original names, candidates, parties and votes are preserved.
Reservation suffixes are excluded from name comparison, as in existing joins.
No fuzzy matching or point geocoding is used.

The older OpenCity/LGD West Bengal geometry is not substituted for the changed
seats. The [earlier comparison](west-bengal-alternative-comparison.json) records
its difference from this reference. Roster agreement and valid geometry do not
certify every boundary segment, village assignment or legal extent; these
downloads remain approximate map references.

## Credits and source terms

Credit **Election Commission of India** for the attributed results-map geometry
and official constituency documents, and **saisantoshv3 / assemnbly_gis_files**
for the GeoJSON conversion and mirror. The mirror does not specify a data
licence. [ECI's published website terms](https://www.eci.gov.in/terms-and-conditions)
are linked without asserting a CC or public-domain licence. Attribution and
public availability do not change the source terms. Original result archives
and other boundary components retain their existing credits and terms.

## Reproduce

Download the two pinned original GeoJSON files listed in the provenance, then:

```text
python scripts/prepare-recent-electoral-boundaries.py --source-dir path/to/originals --output .cache/recent-ac/output
```

Use the prepared GeoParquet files as `ac-assam2023` and `ac-wb2016` in the
GIS input JSON and run the build, validation and packaging commands in
[GIS.md](GIS.md). The result ZIPs include the provenance, roster and preparation
audit. Source hashes, full seat rosters, coordinate bounds, names and geometry
validity are checked before output.

## Coverage after the update

| Archive | Added winner records | Total mapped winners | Remaining contests outside winners |
| --- | ---: | ---: | ---: |
| in-rolls | 133 | 3,491 | 1 |
| tcpd | 13 | 46,545 | 18,104 |

All 126 Assam 2026 results and seven recent West Bengal contests now have polygons.
The recent archive's only remaining unmapped contest is non-territorial Sangha.
TCPD gains 13 West Bengal contests from 2016 and 2021. Previous winner attributes
and geometry bytes are unchanged. Bhavnani, ECI 2024 and SAGE downloads are unchanged.
The [comparison](recent-ac-join-review.json) and [added joins](recent-ac-joins.csv)
record the exact additions. Source-record tracing and geometry readback checks pass.
