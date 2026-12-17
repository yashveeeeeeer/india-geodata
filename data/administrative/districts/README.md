# District Boundaries

District-level administrative boundaries of India.

## In-Repository Files

Census shapefiles from DataMeet are stored directly in the repository:

| Directory | Description |
|-----------|-------------|
| `census-2001/` | District boundaries from Census 2001 (shapefile) |
| `census-2011/` | District boundaries from Census 2011 (shapefile) |

## Census 2011 district Shapefile

[Original ZIP](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/districts-census-2011.zip) · [Cleaned ZIP](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/cleaned-districts-census-2011.zip) · [DataMeet source](https://github.com/datameet/maps/blob/master/Districts/README.md) · [CC BY 2.5 India](https://creativecommons.org/licenses/by/2.5/in/)

The original ZIP matches the Census 2011 download on the website. The cleaned copy separates two loops in the Cuddalore ring (Tamil Nadu, code 617, row 124). Both versions have 640 district codes and a code-zero “Data Not Available” record. Keep that record out of district totals.

The cleaned ZIP retains all 831 directed edges of Cuddalore, every other geometry, all attributes and the projection. All 641 geometries are valid and nonempty. The record index was rebuilt. Optional spatial indexes are omitted. The layer still contains 162 overlapping pairs, including a sliver of about 2 m² between Cuddalore and Puducherry. Use one version only.

### How to verify the 2011 copy

Cuddalore's exterior visited two vertices twice. Splitting the ring at those repeated vertices makes two interior rings without moving any coordinates. Both the linework and structure methods in GEOS produce the same footprint. The signed WGS 84 area calculation changes by less than 0.000001 m². The 2012 checked VIIRS district layer has the same Cuddalore footprint. It uses the same boundary edition and provides a consistency check.

Pyogrio and PyShp read back all 641 records. Only row 124 changes in the Shapefile geometry records. Rows 1 to 123 and 125 to 641 retain the original record bytes. The attributes and projection files match byte for byte. The code-zero record is row 136. The [year picker](https://yashveeeeeeer.github.io/india-geodata/downloads/districts/) continues to serve the original Census editions.

Run these commands from the repository root with Python 3.12, Pyogrio 0.13.0 and Shapely 2.2.0. The builder reads the original files from Git, checks the original ZIP hash and writes both ZIPs to a new directory.

```bash
python scripts/census_district_ring.py census-check
python -m unittest discover -s tests -p test_census_district_ring.py
```

| Census 2011 ZIP | SHA-256 |
| --- | --- |
| Original | `92bf833f30ae9908edcf269831c5ad7ae42d216f4c00642b0f0fc4cc084ae85c` |
| Cleaned | `086a569865524b14cafd6ddc566cd40461eb1e1ac9b0cdb7feadf114643b675b` |

## Release Files

Available under the GitHub release tag **`admin/districts`**.

| File | Source | Format |
|------|--------|--------|
| `LGD_Districts.parquet` | Local Government Directory | Parquet |
| `LGD_Districts.pmtiles` | Local Government Directory | PMTiles |
| `LGD_Districts.geojsonl.7z` | Local Government Directory | GeoJSONL (7z) |
| `SOI_Districts.parquet` | Survey of India | Parquet |
| `SOI_Districts.pmtiles` | Survey of India | PMTiles |
| `SOI_Districts.geojsonl.7z` | Survey of India | GeoJSONL (7z) |
| `bhuvan_districts.parquet` | Bhuvan (ISRO) | Parquet |
| `bhuvan_districts.pmtiles` | Bhuvan (ISRO) | PMTiles |
| `bhuvan_districts.geojsonl.7z` | Bhuvan (ISRO) | GeoJSONL (7z) |

### Cleaned GeoParquet

| Source layer | Rows | Repaired | Original | Cleaned |
| --- | ---: | ---: | --- | --- |
| SOI Districts | 742 | 70 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/SOI_Districts.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/SOI_Districts.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/cleaned-SOI_Districts.parquet) |
| LGD Districts | 785 | 10 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/cleaned-LGD_Districts.parquet) |
| Bhuvan districts | 663 | 20 | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/bhuvan_districts.parquet) or [GeoJSONL archive](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/bhuvan_districts.geojsonl.7z) | [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/cleaned-bhuvan_districts.parquet) |

Do not sum these footprints as a mutually exclusive national partition. In LGD, Jalore contains Sanchor (about 4,833 km² of overlap). Bhuvan includes only West for Delhi. SOI retains 11 rows without a district code.

Use one version per layer. The cleaned GeoParquets preserve every record and repair polygon rings only. The PMTiles and archives still contain the original editions. See the [checks, row numbers and rebuild instructions](../geometry-checks/).

### Download

The command below retrieves the whole release, including both versions. Use the table above for individual files.

```bash
gh release download admin/districts -R yashveeeeeeer/india-geodata
```

## Sources

- **DataMeet**: Census 2001 and Census 2011 district boundaries from the
  [DataMeet Maps repository](https://github.com/datameet/maps).
- **LGD**: Local Government Directory, Ministry of Panchayati Raj.
- **SOI**: Survey of India.
- **Bhuvan**: ISRO Bhuvan geoportal.

## Coordinate Reference System

WGS 84 (EPSG:4326)

## License

- **LGD, SOI and Bhuvan files** use CC0 (Public Domain).
- **DataMeet district files, including both Census 2011 ZIPs**, use [CC BY 2.5 India](https://creativecommons.org/licenses/by/2.5/in/), as declared in the [dataset-specific README](https://github.com/datameet/maps/blob/master/Districts/README.md).
