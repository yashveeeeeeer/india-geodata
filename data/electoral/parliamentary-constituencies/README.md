# Parliamentary constituency boundaries

[Compare editions, download files and cite this dataset](https://yashveeeeeeer.github.io/india-geodata/datasets/electoral-pc/)

[Choose version and format](https://yashveeeeeeer.github.io/india-geodata/electoral/#datameet-pc).

| Edition | File contents | Terms |
|---|---|---|
| DataMeet national | 2019 reference; 543 features, 2 invalid geometries | CC BY-SA 2.5 India |
| DataMeet simplified | 2019 reference; 543 features, 17 invalid geometries | CC0, Arun Ganesh |
| LGD-labelled release | Mixed vintages; 543 unique `pc_id` values, but only 542 unique state/PC-number pairs; 3 invalid geometries | CC0 as distributed upstream; retain source attribution |
| Susewind 2014 release | 2014 reference; 540 features, 1 invalid geometry | CC BY-NC-SA 4.0 |
| Historical ECI archive | 543 features in 35 state/UT files; CRS undocumented | Archive terms undocumented |
| Community 2024 reference | 543 seat features plus 2 display-only regions | DataMeet CC BY-SA 2.5 India base; Unlicense supplements |

The selector also provides separate Assam 2023, J&K 2022 and Ladakh 2024-reference
downloads. These community maps are approximate display maps, not certified for
small-area allocation. Filter `is_constituency=true` before counting seats in
the new derivatives.

2019-reference and LGD-labelled files predate the Assam 2023 and J&K 2022
redelimitations. Susewind's `2014` denotes an election reference, not a new
delimitation. The historical PC archive matches all 543 seats in ECI's 2004 roster.
Its coordinates are broadly geographic, but the datum and boundary accuracy remain
unverified; nine polygons are invalid. Separate reconstructed editions cover 512 of
those seats. See [coverage, original-archive checks and gaps](../historical-review/README.md).

Sources and checks: [edition index](../../../docs/electoral/editions.json),
[full audit](../../../docs/electoral/validation.json),
[DataMeet source and separate licenses](https://github.com/datameet/maps/tree/master/parliamentary-constituencies).

```bash
gh release download electoral/constituencies -R yashveeeeeeer/india-geodata --pattern '*Parliament*'
gh release download electoral-boundaries-2026-11 -R yashveeeeeeer/india-geodata --pattern '*pc*'
```
