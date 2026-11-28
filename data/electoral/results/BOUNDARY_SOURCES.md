# Boundary source review -- 28 November 2026

This records the historical-boundary v3 review. The subsequent
[recent assembly update](RECENT_ASSEMBLY.md) adds the attributed Assam and West
Bengal map references and supersedes the recent-boundary exclusions below.

This review adds a reconstruction of 338 historical parliamentary constituencies
across 16 states. It does not establish a redistributable post-2023 Assam assembly
map or a verified post-2016 edition for the six affected West Bengal assembly
seats. Those recent gaps remain excluded from the joined downloads.

## Added coverage

| Archive | Added winner records | Total mapped winners | Remaining contests outside winners |
| --- | ---: | ---: | ---: |
| TCPD | 3,106 | 46,532 | 18,117 |
| Bhavnani | 3,015 | 36,695 | 3,015 |

The 6,121 additions are records in overlapping archives, not distinct elections.
One additional TCPD contest has verified geometry but unresolved votes, so its
winner fields remain blank. TCPD now has 73 such contests and Bhavnani has 38.
Every previously mapped winner keeps the same source attributes, boundary ID
and geometry bytes. Detailed counts and state/year breakdowns are in
[the release comparison](boundary-source-review.json).

Recent in-rolls coverage remains 3,358 of 3,492 contests. Its 134 exclusions are
126 redelimited Assam seats, seven contests in the six changed West Bengal seats,
and non-territorial Sangha. ECI's 542 mapped constituencies and SAGE's 658,615
located polling stations are unchanged. Unresolved source results, other
unverified names, earlier frameworks and missing historical states remain
listed with reasons in each archive's `unmatched.csv`.

## Sources assessed

| Source | Published reuse terms | Finding and decision |
| --- | --- | --- |
| [Sandip Sukhtankar / Manasa Patnam corrected assembly map](https://uva.theopenscholar.com/sandip-sukhtankar/data) | Free research use with attribution; author requests sharing improvements. No blanket commercial-use or open-data licence is asserted. | Used as the geometry input for the historical reconstruction. Preserve the research-use conditions and both credits. The author describes rubbersheeting and warns against village-level accuracy. |
| [ECI delimitation archive](https://www.eci.gov.in/146-archive-delimitation-orders) | Used as evidence of factual constituency membership. No GIS redistribution grant is inferred from the government domain. | The 1976 order supplies the numbered assembly membership of each reconstructed parliamentary seat. Source PDF hash and exact physical page references are recorded. |
| [OpenCity West Bengal 2021 KML](https://data.opencity.in/dataset/west-bengal-election-boundaries-maps/resource/60af793c-79c0-4244-ba63-cf4c718aa745) | Catalog labels the resource Other (Public Domain); attributes Bharatmaps and Vaidya R / Oorvani. | The labelled 2021 vintage does not establish the enclave update. The six affected polygons are 99.968% to 99.9999% identical by area to the older LGD layer. Not used for the excluded recent joins. |
| [ramSeraph LGD assembly release](https://github.com/ramSeraph/indian_admin_boundaries/releases/tag/constituencies) and [data policy](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md) | Publisher's CC0 dedication covers rights the compiler holds; requests original-source and DataMeet credit. | Assam still starts with Ratabari, Patharkandi and Karimganj North under the old numbering. Not the post-2023 assembly edition. West Bengal reproduces the older geometry discussed below. |
| [Marma electoral boundaries](https://github.com/Marma-Fintech-Organization/india-electoral-boundaries) | Data licence declares CC BY-SA 4.0; per-feature source attribution remains incomplete. | Assam AC 1 is Ratabari, demonstrating the older arrangement. Not a replacement for the redelimited map. |
| [ElectionLens](https://github.com/ElectionLens/ElectionLens) and [Garudadev assembly data](https://github.com/GarudadevDataServices/indian_mlas) | No clear additional data redistribution grant established in the inspected repository files. | ElectionLens documents a DataMeet-derived Assam layer and acknowledges that it may lag the 2023 changes. Neither lead establishes the required updated, cleared boundaries. |
| [ECI 2026 mirror](https://github.com/saisantoshv3/assemnbly_gis_files/tree/730263a08afa3cf7a0cd12db68bcddc90aefcc03) | No licence declared in the mirror. [ECI website terms](https://www.eci.gov.in/terms-and-conditions) did not establish an express grant for these GIS files. | Useful as a diagnostic reference; not copied into our downloadable geometry. A website using this mirror is not an independent source or a new rights grant. |
| [ML Infomap historical maps, listed by Penn Libraries](https://guides.library.upenn.edu/IndiaGISdatasets/IndiaElectionsGIS) | Licensed access for eligible library users; other users need supplier licensing. | Relevant historical vintages exist, but the library listing does not grant public redistribution. Not mirrored. |
| [GRED / Election Data Archive](https://electiondataarchive.org/data-and-documentation/georeferenced-electoral-districts-datasets/) and [licensing](https://electiondataarchive.org/about/licensing/) | ODbL / DbCL, with publisher guidance requesting contact before substantial republication and for commercial use. | The India codebook entry covers 2009, not the missing earlier framework. Does not fill these historical gaps. |
| [skthewimp constituency maps](https://github.com/skthewimp/india-constituency-maps) | MIT for code/documentation does not establish a licence for the underlying map data. | Historical PC files also have unresolved coordinate-reference provenance. Not used. |

The OpenCity catalog could be read through its indexed public metadata, but direct
resource access encountered a verification challenge. Geometry was inspected from
the [mirror that explicitly cites the OpenCity resource](https://github.com/alaha999/westbengal-poll-2021/blob/ea61c1669425dbb39ac354f02707af5b09f90031/data/wb_acs_map.kml).
We have not verified a byte-for-byte match against a direct OpenCity download.
That limitation is another reason not to treat it as an authoritative new edition.

## West Bengal comparison

The affected recent assembly seats are 1, 5, 6, 7, 8 and 9. Their OpenCity/LGD
area overlap is recorded in [the comparison](west-bengal-alternative-comparison.json).
Mekhliganj (AC 1) still has 36 polygon components in the inspected KML. Its area
intersection divided by union with the 2026 ECI mirror is about 0.797; the other
five affected seats range from about 0.849 to 0.913. Areas were measured in
equal-area EPSG:6933 after geometry repair.

These measurements identify a material version difference; they do not certify
which individual boundary segment is correct. The 2026 mirror is not a survey
benchmark and its reuse terms remain unresolved. A year in a filename or map
title is insufficient evidence for restoring these joins.

## Historical reconstruction

The [composition CSV](historical-pc-composition.csv) records each parliamentary
seat's complete assembly membership, the expected input assembly names and the
ECI PDF page. The [provenance](historical-pc-provenance.json) pins the source
Shapefile components and the official PDFs by SHA-256.

The 16 included states are Andhra Pradesh (undivided), Assam, Gujarat, Haryana,
Himachal Pradesh, Karnataka, Kerala, Maharashtra, Manipur, Meghalaya, Odisha,
Punjab, Rajasthan, Tamil Nadu, Tripura and West Bengal. Their 2,584 assembly
polygons form 338 parliamentary polygons. Use is limited to elections from 1977
through 2008, with a compatible delimitation ID where the results provide one.

The input assembly file contains 248 parent-PC number disagreements within this
subset. Examples include Kerala's Taliparamba and North Wynad, West Bengal's
Farakka and Tripura's Krishnapur. The reconstruction uses ECI membership instead
of the input PC or district fields. The [membership comparison](historical-pc-membership.csv)
retains the original labels alongside the derived membership; original source
files are not edited.

The ECI scan has printed numbering errors as well as OCR errors. Four cases have
explicit notes in the composition CSV:

- Patapatnam is AC 6, confirmed in Part B on physical PDF page 13; Part A prints 5.
- Calicut-II is AC 25 and Sultan's Battery is AC 30, confirmed on pages 221-222;
  the printed Part A line places 25 in the wrong position.
- Bundi is AC 106, confirmed on page 410; Part A repeats 105, which belongs to Patan.
- Katwa is AC 280, confirmed on page 604; Part A prints 80, which is Ranaghat East.

Twenty-one updated parliamentary names are corroborated by the same numbered
state roster in ECI's 2004 report. Solapur/Sholapur is also corroborated by the
pre-2008 map roster at Maharashtra PC 37 and both result archives. Aliases are
restricted to the reviewed historical edition and seat number. Other result-name
errors generally require the existing row-by-row cross-archive checks. Eleven
additional spelling, suffix and city-name variants are explicitly reviewed in
the composition CSV, including Rohtak(PC), Ernakulum, Chickmagalur and
Thiruvananthapuram. They require the same state and historical seat number.
Parliament independently records the 2005 Rohtak and 1997 Ernakulam members in
the sources linked in the provenance. The conflicting Maharashtra/AMBALA record
does not receive a name exception.

TCPD's 1981 Nandurbar by-election row 81507 uses seat code 51 and the spelling
NANDRBAR(ST). ECI's Maharashtra schedule identifies Nandurbar as PC 15, within
a 48-seat state roster. The join correction is restricted to that exact source
row, year, original number/name, poll, candidate, party and vote count.
The original code 51 and all original winner attributes remain in the result;
only the linked boundary uses 15. The
[independent election atlas](https://www.indiastatpublications.com/pdf_Samples/Election_Atlas/Election_Atlas_Of_India.pdf)
also reports the 1981 Nandurbar contest with G. M. Hodlya and 188,550 votes.

Thirteen invalid input polygons in the selected states are repaired before
union. The 338 outputs have valid, nonempty polygon geometry in EPSG:4326.
Each included assembly seat is consumed exactly once. This establishes
computational validity and complete membership, not positional accuracy.

## Reproduce and reuse

Run:

```text
python scripts/build-historical-pc.py --assembly-file path/to/AC_All_Final.shp --output .cache/historical-pc
```

Add the generated GeoParquet to the GIS input JSON under `pc-pre2008`, then run
the existing review, build, validation and packaging commands in [GIS.md](GIS.md).
The builder checks original input hashes, seat identities, complete partitions
and polygon validity. The result ZIPs include the composition, provenance,
membership comparison and reconstruction audit.

Credit **Sandip Sukhtankar and Manasa Patnam** for the underlying geometry and
**Election Commission of India** for constituency composition and name evidence.
Research-use conditions remain attached to the geometry. Result archives retain
their own terms. The reconstruction is publicly shared as an improvement, as
requested by the geometry author; it is not certified official GIS.

Earlier delimitation frameworks, the excluded historical states and changed
recent Assam/West Bengal assembly seats need additional evidence. They are not
filled with modern polygons or inferred from place-name geocoding.
