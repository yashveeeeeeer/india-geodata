# Assembly constituency boundaries

[Compare editions, download files and cite this dataset](https://yashveeeeeeer.github.io/india-geodata/datasets/electoral-ac/)

[Choose version and format](https://yashveeeeeeer.github.io/india-geodata/electoral/#susewind-ac).

| Edition | File contents | Terms |
|---|---|---|
| DataMeet national | Mixed pre/post-2008; 4,182 rows, 4,102 unique state/AC keys | CC BY 2.5 India |
| LGD-labelled release | Mixed vintages; 4,177 rows, 4,103 unique state/AC keys | CC0 as distributed upstream; retain source attribution |
| Susewind 2014 release | 2014 election reference; 4,076 features, incomplete | CC BY-NC-SA 4.0 |
| Historical ECI state files | 4,109 rows; CRS missing, coordinates misplaced | Archive terms undocumented |
| Corrected historical ACs | Pre-2008 reference; author's April 2012 file, 4,109 features | Research use; credit Sandip Sukhtankar and Manasa Patnam |

The selector also lists J&K 2022, Sikkim's 2024-reference map and five external
2026-reference state files including Assam's post-2023 framework.

There was no nationwide 2014 delimitation. DataMeet and LGD retain 524 rows
labelled `Pre delimitation`. Modern LGD codes do not establish the boundary year.
The Susewind conversion has missing seats; [conversion notes](https://github.com/yashveeeeeeer/india-geodata/releases/download/electoral/constituencies/Susewind_notes.txt)
list 16 known losses, not an exhaustive missing-seat list.

DataMeet national: EPSG:4326. Release Parquet: OGC:CRS84. Historical ECI state
files: unknown CRS. Do not assign EPSG:4326 to the misplaced AC coordinates.
The corrected source matches all 4,109 original seat identities but remains
approximate research geometry. See [coverage and positional checks](../historical-review/README.md).

Sources and checks: [edition index](../../../docs/electoral/editions.json),
[full audit](../../../docs/electoral/validation.json),
[DataMeet source](https://github.com/datameet/maps/tree/master/assembly-constituencies),
[Susewind source](https://doi.org/10.4119/unibi/2674065).

```bash
gh release download electoral/constituencies -R yashveeeeeeer/india-geodata --pattern '*Assembly*'
gh release download electoral-boundaries-2026-11 -R yashveeeeeeer/india-geodata --pattern '*ac*'
```
