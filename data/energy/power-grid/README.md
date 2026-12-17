# Power Lines & Substations

Mapped power and minor distribution lines, cables and substations; OSM coverage is incomplete.

Version: 2026-11-27 · v2 (minor lines included). Source snapshot: 2026-11-27. CRS: EPSG:4326.

OpenStreetMap contributors, via dated Geofabrik India extracts. Derived power-grid database under ODbL 1.0. https://www.openstreetmap.org/copyright

Credit: OpenStreetMap contributors / Geofabrik.
Reuse: ODbL-1.0 (https://opendatacommons.org/licenses/odbl/1-0/).

OSM power=line, power=cable and power=minor_line ways and power=substation nodes/areas are included. Minor lines are community-tagged distribution lines, usually overhead on poles; no voltage threshold is inferred. Minor-line candidates sharing a segment with existing linework or another minor line are withheld pending review; crossings and shared endpoints are retained. Towers, generators and power plants are outside this extract. Voltage is retained as tagged, including multiple values; missing voltage is blank. Tags do not establish an authoritative transmission/distribution classification or operating status. Non-area relations are not converted into invented substation polygons. Distinct OSM line IDs at coincident geometries are retained, since circuits may differ. Reviewed duplicate substation footprints are represented once; source_aliases_json retains the other original IDs and tags. source_date is the Geofabrik edition date; osm_updated_utc is an edit timestamp, not an observation date. The boundary mask is a selection convention, not a statement on disputed borders.

Join formats using feature_id. The CSV has WKT geometry; the GeoPackage separates power_lines, substation_points and substation_polygons. Minor distribution lines use the minor_distribution_lines layer in GeoPackage and the layer/power fields in CSV and GeoJSON. Earlier editions remain available and do not contain minor distribution lines. Keep OpenStreetMap attribution and the ODbL licence with redistributed or derived databases.

Downloads: https://yashveeeeeeer.github.io/india-geodata/grid-urban/#energy-power-grid

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/energy-power-grid/)
