# India country outlines

[Choose and download a country outline](https://yashveeeeeeer.github.io/india-geodata/country-boundaries/).

For a full mainland-and-islands clip, use [india-soi.geojson](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/administrative/country/india-soi.geojson), the existing SOI variant distributed by DataMeet.

| File | Coverage |
| --- | --- |
| `india-soi.geojson` | Mainland, Lakshadweep and Andaman and Nicobar |
| `india-osm.geojson` | OSM variant, including the island groups |
| `india-composite.geojson` | Composite variant; the Kavaratti reference point is absent |
| `india-land-simplified.geojson` | Partial northern geometry only, south limit 21.936 N. Not a whole-India boundary |

The partial file and all existing download URLs are retained unchanged. It must not be used as a national clipping mask. The `disputed/` files describe individual claimed/disputed areas, not complete national outlines.

`coverage-audit.json` records source SHA-256, geometry validity, extents and reference points. SOI and OSM contain the checked mainland and island points. This is a coverage check, not certification of every boundary segment. Historical applicability and source reference dates remain unverified.

Source: [DataMeet Maps](https://github.com/datameet/maps). CRS: EPSG:4326. Existing collection attribution: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) -- DataMeet Community; retain upstream attribution for each source variant.
