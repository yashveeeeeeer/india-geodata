# Historical constituency joins across the 2000 state reorganisations

Two additional parliamentary editions reconstruct seats from the existing
Sandip Sukhtankar and Manasa Patnam assembly polygons. The ECI 1976 order
establishes constituency membership. The 2000 reorganisation schedules establish
the later changes, and ECI's 2004 numbered roster verifies successor-state
parliamentary numbers and names.

| Edition | Election period used | Coverage |
| --- | --- | --- |
| `pc-pre2000` | 1977-1999 | Bihar 54, Madhya Pradesh 40, Uttar Pradesh 80 |
| `pc-post2000` | 2001-2008 | Bihar 40, Madhya Pradesh 29, Uttar Pradesh 80, Jharkhand 14, Chhattisgarh 11 |

These are 348 edition-specific features, not 348 additional constituencies in
one election. The earlier 338-seat reconstruction remains unchanged. Both new
editions are available under Boundaries, Parliamentary (PC), India. TCPD and
Bhavnani downloads include the compatible joins automatically.

## Verified composition and identities

The reconstruction uses 1,047 uniquely identified assembly polygons. The
pre-2000 edition consumes 1,044 of them; three retained Uttar Pradesh segments
belonged to unavailable hill constituencies. The post-2000 edition consumes all
1,047 exactly once. Membership lists are checked for missing or duplicate
segments, source names, unique constituency keys and valid polygon output.
Incorrect source parent-PC fields do not determine the dissolve.

State reorganisation changed geography as well as numbering. Sidhi loses
Manendragarh and Baikunthpur. Bareilly gains Baheri, Muzaffarnagar gains Deoband,
and Saharanpur gains Nagal. The Bihar/Jharkhand border also changes parliamentary
membership. These changes have separate geometry and explicit period gates.

`historical-reorganisation-pc-composition.csv` records every component key and
the relevant official PDF pages. `historical-reorganisation-ac-crosswalk.csv`
pins the 1976 assembly identities to the retained map keys, including reordered
Jharkhand and Chhattisgarh seats. It also supports verified assembly spelling
joins. `historical-ac-name-evidence.csv` records ten additional numbered
assembly spelling checks. No fuzzy name matching is used in the join process.

The original Bihar Act scan prints 41 beside Bahragora in Jamshedpur's
parliamentary composition. Its assembly schedule on physical page 29 identifies
Bahragora as 44; 41 is Jharia. The reconstruction uses the identified Bahragora
polygon, 44. It does not transfer Jharia into Jamshedpur.

## Source evidence and reuse

- [ECI delimitation archive](https://www.eci.gov.in/146-archive-delimitation-orders):
  1976 order, physical pages 80-84, 234-237 and 475-481 for the new parliamentary
  composition. Exact PDF URL and SHA-256 are pinned in the provenance.
- [Bihar Reorganisation Act, 2000](https://www.mha.gov.in/files/acts_rules_documets/BiharReorAct2000_130913_0.pdf):
  Second Schedule, physical pages 25-31.
- [Madhya Pradesh Reorganisation Act, 2000](https://mha.gov.in/files/acts_rules_documets/MPReorgAct2000_130913_0.pdf):
  Second Schedule, physical pages 24-30.
- [Uttar Pradesh Reorganisation Act, 2000](https://mha.gov.in/files/acts_rules_documets/UPReogAct2000_130913_0.pdf):
  Second Schedule, physical page 26.
- ECI General Elections 2004, Volume I, successful-candidate roster, physical
  pages 88-99. Exact PDF URL and SHA-256 are pinned in the provenance.
- [CEO Rajasthan, Bundi 2003](https://election.rajasthan.gov.in/acanalysis/ac106.htm):
  verifies assembly number 106 and the Bundi spelling.
- [Sandip Sukhtankar's data page](https://uva.theopenscholar.com/sandip-sukhtankar/data):
  geometry credit to Sandip Sukhtankar and Manasa Patnam. Research use with
  attribution; the author requests sharing improvements. This is not a blanket
  open or commercial-use licence. The original source files remain unchanged.

Official schedules establish factual membership; no GIS licence is inferred
from them. Derived polygons retain the approximate, rubbersheeted research
geometry and its source terms. Valid geometry and verified membership do not
establish village-level or legal positional accuracy.

## Remaining exclusions

Pre-1977 constituencies, Delhi's earlier arrangements, earlier state-specific
delimitations, missing historical hill polygons and incompatible delimitation
IDs still require suitable evidence and geometry. The five unavailable
pre-2000 Uttar Pradesh PCs are Tehri Garhwal, Garhwal, Almora, Naini Tal and
Hardwar. Later 70-seat Uttarakhand assembly shapes cannot substitute for their
older assembly components. The new automatic joins exclude 2000 because year
alone does not resolve the transition date and numbering scheme.

Conflicting result names or numbers are not repaired by resemblance. Tripura
includes historical rows carrying names inconsistent with the numbered
historical roster; those require independent record-level corroboration.
Missing or negative votes, zero totals and tied top candidates remain unresolved
even when geometry is verified. Such geometry is retained in the separate
unresolved-results layer, with candidate, party and votes blank.

## Rebuild

```text
python scripts/build-reorganisation-pc.py --assembly-file AC_All_Final.shp --output historical-boundaries
```

Add the two resulting GeoParquet paths to the GIS input manifest as
`pc-pre2000` and `pc-post2000`. Then run the result builder and validation
commands in [GIS.md](GIS.md). Source hashes and reviewed-table hashes are checked
before boundary reconstruction. Regression verification records that previously
published joins retain their boundary IDs, coordinates and election attributes.
