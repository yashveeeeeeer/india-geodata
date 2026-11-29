# Alternative power-grid source review

Checked on 2026-11-29 against the published Geofabrik 2026-11-27 extract. No additional power features were accepted in this review. Absence from the published extract is not evidence of a new, current asset.

| Candidate | Verified finding | Decision |
| --- | --- | --- |
| [OpenInfraMap](https://openinframap.org/about) | The publisher explicitly states that all displayed infrastructure comes from OpenStreetMap. ODbL. | Same upstream source; no duplicate entry. |
| [NCCI powerlines](https://www.conservingcentralindia.org/powerlines) | The publisher describes a June 2017 OSM extract. | Older subset of the same source; no duplicate entry. |
| [VEDAS transmission mirror](https://github.com/ramSeraph/indian_power_infra/releases/tag/power-lines) | Downloaded 27,767 features with 27,767 unique `osm_id` values. 26,274 match the current extracted OSM IDs. The mirror labels the file ODbL and describes likely OSM lineage; the file itself confirms OSM identifiers and tags. | Do not append historical records just because their IDs are absent today. |
| [REC/Bharatmaps substation mirror](https://github.com/ramSeraph/indian_power_infra/releases/tag/power-stations) | Downloaded 8,879 records. `objectid` is not globally unique: 4,962 repeated occurrences; 254 repeated geometries. The live upstream service timed out during this review. | No verified upstream geometry/identity reconciliation or dataset-specific reuse grant; held back. |
| [IndianOpenMaps reuse statement](https://github.com/ramSeraph/indianopenmaps/blob/main/DATA_LICENSE.md) | CC0 relinquishes the republisher's own rights. [REC's website policy](https://recindia.com/copyright-policy) permits accurate attributed reproduction of site material but excludes third-party copyrights. Its applicability to the separate Bharatmaps GIS layer was not established. | Do not describe the upstream GIS data as verified CC0. |
| [VEDAS Energy Map](https://vedas.sac.gov.in/energymap/site/about.html?lang=english) | Official overview describes substation and transmission data from utilities and restricted authorised-user access. The public homepage does not grant an open data licence. | Public visibility alone does not verify a downloadable open GIS source. |
| [World Bank Gridfinder](https://energydata.info/dataset/dashboard/derived-map-of-global-electricity-transmission-and-distribution-lines) | CC BY 4.0. Routes are predicted using lights, roads and existing network data; the publisher describes model accuracy at 1 km. | Useful as a separate modelling product, but not verified missing physical grid routes. Not merged. |

## VEDAS unmatched-ID reconciliation

The 1,493 IDs absent from the extracted power dataset were checked against the full 2026-11-27 India PBF, not just the exported layer:

- 975 IDs are absent from that dated country extract. This does not prove deletion globally or a missing current asset.
- 518 ways exist: 122 without a `power` tag; 112 generators; 117 plants; 120 minor lines; 4 switchgear; 6 towers; 19 compensators; 14 transformers; 1 heliostat; 1 electrode; 2 substation ways.
- None is currently tagged `power=line` or `power=cable`.
- The two substations are `way/230905861` and `way/279472255`, already recorded among the five open substation outlines withheld by the existing pipeline. The old VEDAS line geometry does not supply a closed site boundary.
- Minor lines remain outside the existing transmission/cable extract's stated scope. Plants already have their own catalog entry; other asset types were not repackaged as transmission lines.

## Evidence fingerprints

| Download | SHA-256 |
| --- | --- |
| `Vedas_Power_Transmission_Lines.parquet` | `eba5c29488964da146365373ebee2bf5eb182cdc7873b58b036a3851e2eb3f42` |
| `Bharatmaps_REC_Power_Sub_Stations.parquet` | `13ac13783279757069598482df462b613628b9e8fce2de2a5572a03e3b94ece8` |
| Geofabrik `india-261127.osm.pbf` | `faf4a1688f2a6af37e8e3b546b7574fedf73be4816f30a22eb8484b0db3e0687` |

Reproduce the ID comparison by prefixing VEDAS `osm_id` with `way/` and comparing with `feature_id` from `extract-power-grid.py`. Scan only the remaining way IDs in the full dated PBF with pyosmium's `IdFilter` and retain their current tags. Original downloaded files remain in the local source cache; none is republished by this review.

Remaining gaps: unmapped OSM assets, minor distribution infrastructure outside the selected scope, and the five unresolved open substation outlines. No national completeness percentage is asserted.

Subsequent scope update on 2026-11-29: the 2026-11-27 v2 power edition includes verified OSM `power=minor_line` additions. The earlier comparison above describes the original edition. Unmapped assets, six overlapping minor-line candidates pending review, and five open substation outlines remain unresolved.
