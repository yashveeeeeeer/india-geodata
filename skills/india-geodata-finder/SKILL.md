---
name: india-geodata-finder
description: Find, choose and download GIS and geospatial data for India from the India Geodata catalogue - boundaries (state, district, tehsil, block, village, ward, pincode, police), assembly and Lok Sabha constituencies, election results, census, roads, railways, rivers, buildings, rainfall, land use, nightlights. Use when a task needs an Indian map, shapefile, GeoJSON or place-level dataset, or a join to Indian administrative or electoral units. Checks that the boundary year fits the data year.
license: MIT
---

# India Geodata Finder

Find the right file in [India Geodata](https://github.com/yashveeeeeeer/india-geodata), a catalogue of 100-odd Indian geospatial datasets. Finding a file is the easy part. Most of this skill is about not picking the wrong edition.

## 1. Pin down the request

Work out these from the task before searching. Ask only if the answer changes the file and cannot be inferred.

- **Unit:** district, tehsil, village, ward, AC, PC, pincode, point, raster.
- **Reference year of the user's data.** This decides the boundary edition. It is not today's date.
- **Use:** a display map, a join, or an area calculation. Also whether it will be published or used commercially, since licences differ.

## 2. Search the live catalogue

The catalogue changes often, so never answer from memory about what it holds. Run from this skill's folder:

```bash
python3 scripts/catalog.py list                  # every dataset, one line each
python3 scripts/catalog.py list rail             # only lines matching all the words
python3 scripts/catalog.py show admin-districts  # dates, sources, licence, files, URLs
python3 scripts/catalog.py show infra-railways --match parquet
python3 scripts/catalog.py editions PC           # constituency editions with cautions
```

It needs PyYAML. `uv run scripts/catalog.py ...` supplies it if the interpreter lacks it.

A word filter can miss synonyms (tehsil / taluka / subdistrict, pincode / postal). If it returns nothing, read the full `list` before concluding that the data is absent.

Some catalogue entries omit files that are in their GitHub release, the LGD and Survey of India districts among them. `show` checks the release and adds these. Where a release is shared, a few of the added files may belong to another dataset.

Then open the dataset's README (`show` prints the link). Known defects, row counts and column notes are often only there.

## 3. Match the boundary year to the data year

| Data | Boundaries |
|---|---|
| Census 2001 or 2011, and surveys coded to them | The Census 2001 or 2011 file in `admin-districts` |
| Earlier census years | `census-historical`, after reading its README for defects |
| Current administrative data | LGD files in `admin-*` |
| Election results | The edition from `editions AC` or `editions PC` that covers that election |

**A complete code match does not prove the boundaries match.** In the LGD district file checked in December 2026, all 640 Census 2011 codes were present, so a join to 2011 data succeeds on every row. But over 130 of those districts had lost more than a fifth of their 2011 area to new districts. The parent keeps the code and the polygon shrinks. The file's `year_stat` column does not flag this: Jodhpur is labelled `2011_c` at about 7% of its 2011 area.

For election maps:

- 2008 delimitation redrew most seats. Use pre-2008 boundaries for the 2004 Lok Sabha and earlier.
- J&K (2022) and Assam (2023) were redrawn again. A "2019" PC file is wrong for both in 2024.
- A year in a file name may be the election it was used for, or the date it was collected. Read `vintage` and `caution`.

If the catalogue says a source date is unverified, say so. Do not infer a year from the file name or the `last_updated` field, which is the date of the catalogue entry.

## 4. Choose the file and download

- Check the size first. Some releases run to many GB. Prefer a state or single-layer file over a national one.
- Parquet is usually the simplest for analysis. Use GeoJSON or a shapefile when the user's tool needs it. PMTiles is for web maps, not analysis.
- `geojsonl.7z` must be extracted first. Files ending `.7z.001`, `.7z.002` need every part.
- Download only the chosen file, using its URL from `show`. `gh release download TAG` without `--pattern` fetches the whole release.

Python: `geopandas.read_parquet("file.parquet")`.

R, where `sf` is often built without a Parquet driver:

```r
arrow::read_parquet("file.parquet") |>
  tibble::as_tibble() |>
  dplyr::mutate(
    geometry = sf::st_as_sfc(structure(as.list(geometry), class = "WKB"), crs = 4326)
  ) |>
  sf::st_as_sf()
```

Both assume a `geometry` column in longitude-latitude. Check the file's CRS.

If the dataset has no files, it is an external link. Send the user to the publisher.

## 5. Check before using it

1. Row count against the expected number of units, and whether the key is unique. Multipart units may be stored as several rows.
2. Join on codes, not names. Keep codes as text and settle zero-padding first. District numbers that restart in each state need the state code too.
3. List unmatched rows from both sides. Never drop them silently.
4. Look for non-units: "Data Not Available" polygons, disputed areas, display-only shapes. The LGD district file has rows for Mirpur and Muzaffarabad with code 0.
5. Project to an equal-area or metric CRS before calculating areas or distances.
6. Plot it once. Displaced states and missing islands are obvious on a map and invisible in a table.

National outlines differ in how they show disputed borders, and this is legally sensitive in India. For maps to be published there, start from the Survey of India variant in `admin-country`, and tell the user which outline was used.

## 6. Report back

Give the user:

- the file chosen, its URL and size
- the boundary year, or that it is unverified
- the original source and licence, not just "India Geodata". Licences vary by file, and some bar commercial use
- what did not match, and any known defect that affects this use
- the runner-up, if the choice was close

## If it is not in the catalogue

Say so, then try [DataMeet](https://github.com/datameet/maps), the [LGD directory](https://lgdirectory.gov.in/), [Survey of India](https://onlinemaps.surveyofindia.gov.in/), [Bhuvan](https://bhuvan.nrsc.gov.in/) or OpenStreetMap. For constituencies, [india-constituency-maps](https://github.com/skthewimp/india-constituency-maps) has pre- and post-2008 shapefiles in one schema.

If you find an error in the data, tell the user. The catalogue takes corrections as issues and pull requests, but open one only when the user asks.
