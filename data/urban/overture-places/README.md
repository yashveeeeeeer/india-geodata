# Overture Places in India

[Choose a state or category](https://yashveeeeeeer.github.io/india-geodata/places/) · [Overture Places guide](https://docs.overturemaps.org/guides/places/)

## Choosing a download

- Each `places-XX.zip` contains a GeoParquet file for one state or union territory, with all categories. XX is the two-digit LGD code. Use `places-00.zip` for 3,360 points without a unique state match.
- Each `categories-*.zip` contains one or more national GeoJSON files. Nine popular categories have their own ZIP. Look up the remaining files in `places-counts.csv` using the archive column. The 201,459 records without a basic category are in `unclassified.geojson` in the T-Z group.
- The state and category collections cover the same places. Do not add them together. Filter a state file by `basic_category` or a category file by `state_lgd` to get the intersection. Use `id` to join the collections.
- Extract `places.pmtiles` for web mapping. Zooms 4 to 11 use the `density` layer with counts in `records` for occupied cells of an 8 by 8 grid per tile. Zoom 12 contains the `places` points. Overzoom for closer views. Tile coordinates and confidence are rounded for display.
- The CSV lists observed state and category pairs, total records and counts with confidence at least 0.8. This optional threshold describes evidence that a place exists. It does not guarantee that a location is open, unique or correctly mapped.

## Scope and attribution

We filtered the 18 November 2026 Overture release using actual point geometry against the [DataMeet Maps](https://github.com/datameet/maps) India outline (SOI variant, CC BY 4.0). Of 4,756,016 distinct source IDs, 4,752,656 intersect exactly one [LGD state polygon](https://github.com/yashveeeeeeer/india-geodata/releases/tag/admin/states). The state layer's reference date is unverified. Unmatched and ambiguous records have null state fields. We retained names, basic and detailed categories, operating status, confidence, source IDs, provider names and licence lists. Contact details and street addresses are omitted.

Credit Overture Maps Foundation and contributors. Follow the [provider-specific terms](https://docs.overturemaps.org/attribution/#places) for CDLA Permissive 2.0, CC0 and Apache 2.0. Keep the credits and terms with redistributed data, including the [Foursquare notice](https://opensource.foursquare.com/places-notice-txt/). The archive includes the applicable texts. The source and licence columns contain distinct values separated by pipes, with no implied positional pairing.

We reopened the state files, counted every category file and decoded 50,080 vector tiles. Every zoom level accounts for all 4,756,016 records. These checks measure conversion integrity. Coverage and completeness vary by location and source.

## Rebuild

Use Python 3.12 with the repository's constituency data requirements, DuckDB 2.0.1 with its spatial extension and pmtiles 3.8.2. Run from the repository root with empty work and output directories.

1. Read the AWS href in the [00012](https://stac.overturemaps.org/2026-11-18.0/places/place/00012/00012.json) and [00014](https://stac.overturemaps.org/2026-11-18.0/places/place/00014/00014.json) items of the [Places collection](https://stac.overturemaps.org/2026-11-18.0/places/place/collection.json). Save the original files as `source/part12.parquet` and `source/part14.parquet`. Download [LGD_States.parquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/states/LGD_States.parquet) into the same directory. The extractor verifies all three SHA-256 hashes.
2. In `source`, save [apache.txt](https://www.apache.org/licenses/LICENSE-2.0.txt), [cc0.txt](https://creativecommons.org/publicdomain/zero/1.0/legalcode.txt), [CDLA-Permissive-2.0.txt](https://raw.githubusercontent.com/Community-Data-License-Agreements/Releases/main/CDLA-Permissive-2.0.txt) and the [Foursquare HTML](https://opensource.foursquare.com/places-notice-txt/) as `fs.txt`.
3. Build the extract, website counts, archives and manifest.

```sh
python scripts/build-overture-india.py source work
python scripts/package_places.py source work out
python scripts/tile-places.py source work out
```
