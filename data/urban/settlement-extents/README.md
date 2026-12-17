# Urban Settlement Extents

Choose **Urban centres** for the UCDB layer described below, or **Smaller town clusters** for the additional dense/semi-dense clusters documented in [README-town-clusters.md](README-town-clusters.md). Both use the 2025 reference epoch and offer CSV first, with GIS downloads. They occupy distinct areas; municipal boundaries remain a separate dataset.

2025 urban centres of 50,000+ people; 1 km grid-derived extents. Statistics span different years.

Version: R2024A v1.2. Snapshot: 2026-11-29. CRS: EPSG:4326.

Mari Rivero, I. et al. (2024). GHS-UCDB R2024A - GHS Urban Centre Database 2025. European Commission, Joint Research Centre. https://doi.org/10.2905/1a338be6-7eaf-480c-9664-3a8ade88cbcd. Version 1.2, India subset; reprojected and topology checked.

Credit: European Commission, Joint Research Centre / GHSL.
Reuse: CC-BY-4.0 (https://human-settlement.emergency.copernicus.eu/GHSLWeGenerateData.php).

These are model-derived 2025 urban-centre extents, not municipal or legal boundaries. The 1 km grid definition uses population-density and settlement-size thresholds; smaller settlements are not included. Different attributes refer to different years, with modelled/interpolated estimates and projections where documented. The 2026 publication date is not an observation year. Join every thematic table to urban_centres using ID_UC_G0. Geometry appears once, with general characteristics. All 14 additional thematic tables retain their original source values and missing/sentinel codes; common fields can have source rounding differences. The CSV and GeoJSON ZIPs include the thematic CSVs; the GeoPackage contains equivalent non-spatial tables. Original source manuals and readme are included unchanged for field definitions and source-specific qualifications. The regional source archive includes global centroids; those unrelated points are not republished.

Downloads: https://yashveeeeeeer.github.io/india-geodata/grid-urban/#urban-settlement-extents

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/urban-settlement-extents/)
