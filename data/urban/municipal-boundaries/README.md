# Municipal Ward Boundaries

The collection covers 27 city and metropolitan area folders. The available layers
include ward boundaries, municipal limits, zones and facilities in GeoJSON, KML
and Shapefile formats.

## Catalogue copies

Files ending in `.checked.geojson` are derived from the original files alongside
them. Their properties and feature order are unchanged. The original inputs are
listed in `storage.archive_only` in [metadata.json](metadata.json).

- Ahmedabad’s office files contained extra text after the complete GeoJSON.
  The 47 ward offices and six zonal offices match the names and coordinates in
  [AMC Facilities.kml](ahmedabad/AMC%20Facilities.kml).
- Kochi’s 77 ward records are collected in one FeatureCollection. Mumbai’s 2017
  ward file has a GeoJSON extension in the catalogue copy.
- Kanpur’s 58 ward geometries use Web Mercator metres in the original GeoJSON.
  The copy uses WGS84 longitude and latitude. The accompanying Shapefile
  identifies EPSG:3857 as the source projection.
- The other changes close rings and repair invalid polygons with GEOS MakeValid.
  Some repairs produce multiple polygons, lines or points. Retain these parts
  when comparing records. For area calculations, use the polygon components.
  Geometry repair does not establish the official location of a boundary.

Run `python scripts/repair-municipal-geojson.py` from the repository root with
Shapely 2.1 or later and pyproj installed to regenerate these copies.

## Cities

| City | City | City |
|------|------|------|
| Ahmedabad | Kanpur | NMMC |
| Bangalore | Katihar | PCMC |
| Bhopal | Kishangarh | Pune |
| Bhubaneswar | Kochi | Purnia |
| Bodh Gaya | Kolkata | Vadodara |
| Chandigarh | Lucknow | Vijayawada |
| Chennai | Mira-Bhayandar | |
| Coimbatore | MMR | |
| Delhi | Mumbai | |
| Faridabad | | |
| Hyderabad | | |
| Jaipur | | |

## Typical Files Per City

| Layer | Formats |
|-------|---------|
| Ward boundaries | GeoJSON, KML, Shapefile |
| Municipal boundary | GeoJSON, KML, Shapefile |
| Zones / circles | GeoJSON, KML |
| Facilities / amenities | GeoJSON |

File availability varies by city.

## Source

[DataMeet Municipal Spatial Data](https://github.com/datameet/Municipal_Spatial_Data)

## License

The catalogue lists **CC BY 4.0**. Check the source notes in each city folder
for its terms. [Ahmedabad](ahmedabad/Readme.md) specifies CC BY-SA 2.5 India.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/urban-municipal/)
