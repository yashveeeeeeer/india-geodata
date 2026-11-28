# Electoral boundary join review

This records the v2 release review. The subsequent
[boundary source review](BOUNDARY_SOURCES.md) adds historical parliamentary
coverage; the [recent assembly update](RECENT_ASSEMBLY.md) reports the later
Assam and West Bengal additions.

Reviewed on 28 November 2026. This review distinguishes source defects,
incomplete geographic coverage and mistakes in the original join rules.
Original source files are unchanged. Detailed counts are in `join-review.json`.

| Collection | Previously mapped winners | Mapped winners in v2 | Additional unresolved contests with geometry |
| --- | ---: | ---: | ---: |
| in-rolls | 3,021 | 3,358 | 0 |
| ECI 2024 | 542 | 542 | 0 |
| TCPD | 35,875 | 43,426 | 72 |
| Bhavnani | 25,386 | 33,680 | 38 |

This restores 16,182 winner records across overlapping archives, not 16,182
distinct elections. No previously mapped winner is removed or has its candidate,
party or votes changed. Twelve earlier West Bengal parliamentary records receive
the compatible 2014 geometry instead of the later 2019 edition. SAGE's 658,615
located polling stations remain unchanged.

The recent in-rolls collection now has 134 excluded contests: 126 redelimited
Assam seats, seven contests in the six affected West Bengal seats, and Sangha.
TCPD retains 21,223 contests outside the winners layer (72 still have geometry),
and Bhavnani retains 6,030 (38 still have geometry). The reason for every one is
included in the corresponding download's `unmatched.csv`.

## Join rules corrected

- Andhra Pradesh parliamentary numbers: the 2019 DataMeet map retains 18..42
  for Andhra Pradesh. Newer result tables use 1..25; undivided Andhra Pradesh
  tables retain 1..42. The old offset rejected valid matches. Names must still
  agree after the corrected number translation.
- West Bengal: the blanket exclusion from 2016 was too broad. The amendment
  affected ACs 1, 5, 6, 7, 8 and 9, plus PCs 1, 2 and 3. Other compatible ACs
  are restored. The affected PCs before 2016 now use the Susewind 2014 edition.
  [ECI final order of 15 March 2016](https://www.eci.gov.in/eci-backend/public/api/download?url=LMAhAK6sOPBp%2FNFF0iRfXbEB1EVSLT41NNLRjYNJJP1KivrUxbfqkDatmHy12e%2FzVx8fLfn2ReU7TfrqYobgIrhHcmH0H1zVwTA6nR%2Fy1iLt%2FSTLBOCP3SSlWCJGetsovlQU5tQA0dlOH5BqG1dRQEUznkVNb156eBYvAcmid8vH9E%2BzMSZp3eCfkWpn8FL9jBIaoSuPKgaynbi71NSIZkr2kkg88rye%2BcICxvvV2IgNpyRkZjEIXIazJLm8BDu6CHliT4wLqRGsNbsr%2Fd3YcQ%3D%3D).
- Assam: the five November 2024 assembly by-elections used the old constituencies.
  They are restored independently of the redelimited 2026 assembly seats.
  [ECI/PN/150/2024, electoral rolls paragraph III](https://ceowestbengal.wb.gov.in/Downloads/Election/Byeelec_Oct_2024/Press%20Note%20No.150.pdf).
- State reorganisations: retained and transferred assembly constituencies can
  be recovered using the 2000 Acts' Second Schedules. Bihar retained old seats
  1..146 and 165..261; Jharkhand received 147..164 and 262..324. Madhya Pradesh
  transferred 87..176 to Chhattisgarh. Uttar Pradesh retained 17..419.
  Names are checked after the statutory transfer and renumbering; the transferred
  Uttar Pradesh hill seats require a different map.
  [Bihar Act](https://www.indiacode.nic.in/bitstream/123456789/2001/1/200030.pdf),
  [Madhya Pradesh Act](https://mha.gov.in/files/acts_rules_documets/MPReorgAct2000_130913_0.pdf),
  [Uttar Pradesh Act](https://www.indiacode.nic.in/indiacode/bitstream/123456789/2000/1/A2000-29.pdf).
- Missing 2014 assembly shapes: reviewed DataMeet polygons fill gaps in the
  Susewind conversion. They are used only where the primary edition has no key,
  the state has compatible post-2008 boundaries and the seat name agrees.
  Multipart rows are dissolved only when their names agree. Both component
  sources and licences are recorded in the GIS downloads.
- Reservation suffixes such as `(S.T.)`, spelling variants, and the state label
  `Chattisgarh` are normalized for matching. The original attributes remain intact.

## Actual source defects and ambiguities

- Bhavnani has blank constituency names in many Maharashtra records. Of the
  joins restored through independent archive agreement, 1,686 have blank source
  names. The same state, year, numbered seat, candidate and votes match TCPD,
  whose constituency name agrees with the historical boundary. This evidence
  is recorded for each row in [verified-joins.csv](verified-joins.csv).
- TCPD contains conflicting historical constituency labels, including Tripura
  1977: seat 37 is labelled Hrishyamukh, while the compatible historical map
  names seat 37 Santirbazar. Only rows corroborated against the other archive
  with matching candidate and votes receive a name exception. A modern label
  alone is never used to move a historical result to a different seat.
- TCPD's Andipatti 2019 by-election includes `07/03/22` as a candidate with
  87,079 votes, duplicating the genuine `MAHARAJAN.A` / DMK row. The derivative
  selects the genuine row and flags the correction; it does not edit the archive.
  Parliament confirms A. Maharajan as the elected member.
  [Journal of Parliamentary Information, September 2019](https://eparlib.sansad.in/bitstream/123456789/787918/1/jpi_september_2019.pdf).
- TCPD labels the 2015 Tirupati assembly by-election as seat 48. The published
  by-election was for successor-state seat 167, corresponding to 286 in the
  undivided Andhra Pradesh Susewind map. This one event receives an explicit
  number correction with a matching name; the original code 48 is preserved.
  The archive spells the candidate's surname `Suguma`; Parliament's report uses
  `Suguna`. The GIS retains the source spelling rather than silently changing it.
  [CEO notification transcription](https://www.electionin.in/215.html/amp),
  [Parliament's 2015 result report](https://elibrary.sansad.in/server/api/core/bitstreams/6e8314db-b3f8-4a7d-a171-4395f0b7e4c8/content).
- Two other TCPD contests have equal highest votes: Mahad 1962 (12,664 each)
  and Kherapara 1988 (2,591 each). A tie is not itself proof of a source error;
  the declared winner needs separate verification. These are not resolved by
  arbitrarily choosing the first row.
- Missing, zero and negative vote values require interpretation. The TCPD
  assembly file contains 17 values of `-1`, which are not usable vote counts.
  Many single-candidate contests may be unopposed, but that is not inferred
  solely from a missing or zero value. Source-labelled uncontested candidates
  with rank 1 and one candidate are retained. Other ambiguous cases remain
  unresolved, with geometry where it can independently be verified.
- Thirteen recent unopposed assembly outcomes were wrongly treated as missing
  results: ten Arunachal Pradesh seats in 2024, Lumla's 2023 by-election, and
  Soreng-Chakung and Namchi-Singhithang in 2024. The original missing vote values
  remain missing; `result_status=unopposed` distinguishes these outcomes.
  [Arunachal Pradesh elected-member notification](https://ceoarunachal.nic.in/componenthelper/getcomponentfile/34),
  [Lumla returning-officer announcement](https://eastmojo.com/arunachal-pradesh/2023/02/10/arunachal-bjps-tsering-lhamu-wins-lumla-bypoll-without-contest/),
  [Government of Sikkim report, page 2](https://sikkim.gov.in/uploads/SikkimHerald/NOV6N_0_20241107.pdf).

## Boundary-source limitations

The corrected historical AC map has 4,109 features, including 27 invalid source
geometries and 59 inconsistent state labels within state codes. State-code groups
determine the state, and derived polygons are repaired. Jammu & Kashmir has
only 76 records in this source. A valid repaired polygon is not evidence of
survey accuracy. [Source author and reuse terms](https://uva.theopenscholar.com/sandip-sukhtankar/data).

Earlier delimitation editions and unresolved historical name/code conflicts
remain excluded. The recently found pre-2008 PC compilation assigns WGS84
without demonstrating reprojection of its underlying source coordinates; its
code licence also does not establish rights to all boundary data. It is not
used to fill the historical parliamentary gap.
[Compilation methodology](https://github.com/skthewimp/india-constituency-maps/blob/main/scripts/build.py).

Assam's redelimited 2026 geometry is publicly mirrored, but the checked repository
has no data licence and its ECI-origin polygons have no confirmed redistribution
terms in the reviewed material. The six affected West Bengal ACs also need a
verified post-transfer boundary source. These remain gaps in our hosted GIS
packages. [Mirror and stated ECI origin](https://github.com/saisantoshv3/assemnbly_gis_files).

Sangha is a non-territorial constituency and has no constituency polygon.
Surat's uncontested 2024 result is absent from the mirrored ECI and in-rolls
national tables; the 542 reported constituencies remain mapped. Neither gap is
filled with an invented polygon or result.

## SAGE coverage and vote flags

The source contains 1,020,235 polling-station records. There are 658,615 accepted
locations and 361,620 missing locations. All 14,730,288 candidate rows remain
linked by station ID. Missing locations are not placed at constituency centroids.

There are 85,664 missing candidate vote values and no negative votes. Missing
votes affect 18,997 stations. Another flag identifies 7,463 stations with equal
highest vote counts, and 833 stations have inconsistent reported totals. These
categories can overlap; ties and absent values are not automatically source
errors. The derivative preserves the votes and flags uncertainty rather than
inventing a leading candidate. Coordinates agree with the source coordinates,
but the points remain approximate source geocodes.

## What validation establishes

Output polygons are nonempty, valid and in EPSG:4326. Each mapped winner's
candidate, party and vote value traces to an original source row. Every
cross-archive exception has two source-row references. Both GIS delivery formats
are read back, and every archive is checked for integrity and SHA-256 agreement.
These checks establish reproducibility and internal consistency; they do not
certify all source facts or community boundary positions as error-free.
