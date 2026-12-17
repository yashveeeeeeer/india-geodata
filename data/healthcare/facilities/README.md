# Healthcare Facilities

Healthcare facility points and dated hospital and clinic boundaries, grouped under one catalog entry.

[Choose a version and download](https://yashveeeeeeer.github.io/india-geodata/polygons/#healthcare-facilities).

## Dated hospital and clinic boundaries

OpenStreetMap polygon snapshots from 1 January and 27 November 2026 are available as CSV with WKT geometry, GeoPackage and GeoJSON, all in EPSG:4326. These cover mapped hospital and clinic sites only; completeness varies by location. Dates identify the source extracts, not when a site or boundary came into existence.

Sources: [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), with extracts by [Geofabrik](https://download.geofabrik.de/asia/india/). The boundary downloads use [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), including attribution and share-alike requirements. Invalid polygons, conflicting exported IDs, repeated geometry and features outside the repository's India outline are excluded. Every format retains the same boundary IDs.

The original NIC point dataset stays available separately inside the same entry. No unverified point-to-polygon matches are supplied. Its source date is undocumented. Download packages contain provenance; shared [source checks](../../environment/landuse/osm-source-checks.json) and [build instructions](../../environment/landuse/README.md#reproduce-and-update) are retained with the land-use collection.

## Data

### GitHub Release: `healthcare/facilities` (~47 MB)

| File | Format | Size |
|------|--------|------|
| `INDIA_HEALTH_FACILITIES_NIC.geojson` | GeoJSON | 47 MB |

**Download:**

```bash
gh release download healthcare/facilities --repo yashveeeeeeer/india-geodata
```

## Attributes

Point features with properties including facility name, type (PHC, CHC, sub-centre, district hospital, etc.), district, and state.

## Sources

- **NIC HealthGIS** -- https://bharatmaps.gov.in/ (National Informatics Centre)
- [Original point file and source notes](https://github.com/planemad/india_health_facilities#data-sources)

## Original NIC point-data licence

[India Open Government License](https://www.data.gov.in/Godl)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/healthcare-facilities/)
