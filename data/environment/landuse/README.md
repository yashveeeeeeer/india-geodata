# Land Use Classification Data

Land-use and park polygons, with dated OpenStreetMap additions and the original Hyderabad files.

[Choose a version and download](https://yashveeeeeeer.github.io/india-geodata/polygons/#env-landuse).

## Dated OSM additions

Separate land-use and parks/playgrounds layers are available for 1 January and 27 November 2026. Each has CSV with WKT geometry, GeoPackage and GeoJSON downloads in EPSG:4326. All versions stay under this existing catalog entry.

Coverage is partial. Whole features intersecting the existing Hyderabad land-use polygons or Goa are excluded conservatively. Goa's existing coastal land-use data remain in the [coastal collection](../coastal/). These additions do not replace the existing files. Administrative boundaries, forests, waterbodies, buildings and airports are not republished as new collections.

Invalid polygons, conflicting exported IDs and repeated geometry are withheld. Features outside the repository's India country outline are excluded. The same boundary ID appears in every download format. Snapshot dates identify the source extract, not a legal boundary date. No historical features are projected onto modern geometry.

Sources: [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), with regional extracts by [Geofabrik](https://download.geofabrik.de/asia/india/). OSM additions use [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), including attribution and share-alike requirements. Existing Hyderabad files retain their original CC-BY-SA 2.5 terms. The India and Goa reference outlines come from the existing DataMeet collections; Hyderabad coverage comes from the original files below.

The downloadable packages include provenance and counts of excluded records. [Snapshot URLs](osm-snapshots.json) and [source member checksums](osm-source-checks.json) preserve acquisition evidence. The [download index](../../../docs/polygons/editions.json) records content hashes and reference input hashes.

## Reproduce and update

Install `requirements-electoral-gis.txt`, then use `scripts/fetch-osm-polygon-sources.py` with `--manifest data/environment/landuse/osm-snapshots.json --cache <source-cache>`. Run `scripts/build-osm-polygons.py` with that source cache, a new output directory, an immutable release base URL, and `--existing-index docs/polygons/editions.json`.

The builder keeps prior editions and skips a snapshot if its features and attributes are unchanged. A changed existing dated edition is rejected instead of overwritten. Check the output before running `scripts/register-polygon-downloads.py` and regenerating the catalog. Future snapshots are added manually; no automatic update schedule is implied.

## In-repo Files

Located in the `hyderabad/` subdirectory:

| File | Format | Description |
|------|--------|-------------|
| `Hyderabad_Landuse.geojson` | GeoJSON | Hyderabad land use classification polygons |
| `Hyderabad_Landuse.zip` | Shapefile (zipped) | Hyderabad land use classification polygons |

## Original Hyderabad coverage

| City | Status |
|------|--------|
| Hyderabad | Available |

## Source

- **ArcGIS Online** -- Land use classification layers

## License

**[CC-BY-SA 2.5 India](https://creativecommons.org/licenses/by-sa/2.5/in/)** for the original Hyderabad files, as stated in their original README. Their boundary/source date is undocumented. OSM additions are separately licensed under ODbL 1.0.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/env-landuse/)
