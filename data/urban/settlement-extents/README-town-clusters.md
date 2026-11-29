# Smaller town clusters

2025 dense and semi-dense town clusters; 1 km modelled extents. Excludes existing urban centres.

GHS-SMOD R2023A V2.0, reference epoch 2025. Download snapshot: 2026-11-29. CRS: EPSG:4326.

Schiavina, M., Melchiorri, M. and Pesaresi, M. GHS-SMOD R2023A, European Commission, Joint Research Centre. https://doi.org/10.2905/A0DF7A6F-49DE-46EA-9BDE-563437A6E2BA. 2025 epoch, V2.0; India classes 22 and 23 polygonised, clipped and reprojected. Methodology: Pesaresi et al. (2024), Advances on the Global Human Settlement Layer by joint assessment of Earth Observation and population survey data. https://doi.org/10.1080/17538947.2024.2390454.

Credit: European Commission, Joint Research Centre / GHSL; DataMeet for the India selection outline. CC BY 4.0: https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_SMOD_GLOBE_R2023A/copyright.txt

Class 23 is dense urban clusters (5,000 to below 50,000 people); class 22 is semi-dense urban clusters (at least 2,500 people, within an urban cluster and away from centres/dense clusters). Both use four-neighbour cell connectivity, as described in the bundled source manual, printed page 51. These thresholds define the source clusters, not a newly measured population of each clipped polygon. The 2025 epoch is modelled/projected from the R2023A inputs, not a 2025 field survey.

We polygonise only classes 22 and 23 without resampling, clip to the pinned repository India outline, and exclude the existing urban-centre layer. These are connected grid patches, not named or legal towns. No population totals or names are inferred. Rural clusters, dispersed villages and peri-urban cells are outside this layer. Municipal boundaries and building footprints remain separate products. The country outline is a selection convention, not a statement on disputed borders.

feature_id is a derived stable hash of the original class patch geometry and the CSV/GIS join key. source_cells counts cells in that patch before country clipping, not people. area_km2 is the exported footprint area in World Mollweide. clipped_to_india flags country clipping; urban_overlap_trimmed_m2 records tiny reprojection wedges removed to avoid overlap with the exact published urban centres.
