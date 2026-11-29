# Tehri Garhwal and Garhwal: historical source checks

Checked on 29 November 2026. A separate [approximated edition and matching nightlights](../western-approximation/) is now available. It uses later source polygons and retains the historical limitations below. This earlier review and its partial candidate do not certify the exact historical boundary.

| Check | Finding | Required evidence |
| --- | --- | --- |
| Three unmatched village records | Local SOI candidates for Bela, Khurar and Umraula Saur total 2.1191 sq km. All already lie inside the draft Garhwal polygon. The 2006 municipal schedule supports the place names, not their historical perimeters. | Confirm the old-to-new identity and full perimeter before treating these as exact matches. No replacement build is justified now. |
| Dehradun municipality | The local 60-ward union is 71.5987 sq km, compared with the 31.08 sq km earlier municipal entry. The 2007 city map, later ward data and 2041 planning report do not establish the 1975 limit. The 2004 RADIUS paper adds an older ward-map lead but reports a different 28.71 sq km study area. | A closed, identifiable historic perimeter, its amendments and independent geographic controls. Area matching alone is insufficient. |
| Forest allocation | The eight saved polygons total 5.7646 sq km. Agastyamuni P1 alone is only 2.0482 sq km in that source, while the official Jakholi map identifies a much larger northern forest. These polygons are not complete uncertainty masks. | Full F4 extent, old-to-new forest lineage and complete mapped components. Missing area cells in the 2011 table remain unknown, not zero. |
| Legal composition | The 2004 ECI results split six ACs across the two PCs. A union of whole 2001 ACs would misassign territory. The complete 5 November 2001 notification still needs checking. | Close the amendment chain; retain the documented municipal, cantonment and Bah Bazar exceptions. |

Bah Bazar's earlier extent mismatch also remains open. The existing partial pair withholds 95.394 sq km and leaves 256.202 sq km of approximate forest assignment. Those figures describe the draft, not maximum error bounds. Its missing city area is material for nightlights.

[Source references and manual findings](source-review.json) separate source dates, legal scope and observed limitations. [Measurements](source-candidate-checks.json) and [reproduction code](../../../../scripts/check-western-pc-source-candidates.py) check the unchanged local inputs. Source hashes identify the exact files; original maps remain in the local archive under their existing terms.

Run the script with `--soi-candidates`, `--partial-pair`, `--forest`, `--wards`, `--crosswalk` and `--output`, supplying the files named in the measurement report. It produces diagnostics only. Once complete polygons pass date, identity, independent placement, validity and partition checks, reuse the cached raster workflow and verify all nightlights products before publishing.
