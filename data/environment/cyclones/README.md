# Cyclone tracks and district intersections

The [North Indian Ocean archive](https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r01/access/csv/) includes weaker systems as well as named cyclones. The dated source file is included in lossless gzip form. The India extract uses main tracks from the 1980–2025 seasons. Provisional records and secondary tracks are excluded.

## Selection and joins

The extract contains 10,099 positions for 275 systems. Of those systems, 266 have a recorded position inside the national outline. Nine others intersect only along a straight segment between positions. Two systems (1982237N26080 and 2017207N24085) have only one distinct position. They are in the observation and summary files. The line downloads contain 273 paths.

- Join observation `SID` to summary `sid`. Times are UTC. WMO wind is in knots and pressure in hPa. NEWDELHI fields carry agency estimates. Missing measurements stay blank.
- `inside` identifies the 2,959 positions inside the outline. Whole paths preserve offshore portions. The summary peak is the highest available WMO wind anywhere on the path.
- Join the 2,581 storm and district pairs by `sid` and three-digit Census 2011 `district_id`. The spatial test includes touches and compares the entire line or single location with 640 district polygons. It does not estimate landfall, exposure or a damage footprint.
- The website simplifies only the backdrop. Counts use the full DataMeet SOI outline.

## Sources and reuse

[Gahtan et al. (2024), IBTrACS v04r01](https://doi.org/10.25921/82ty-9e16), NOAA NCEI, North Indian Ocean subset dated 10 December 2026, accessed 13 December 2026. [NOAA’s citation guidance](https://www.ncei.noaa.gov/products/international-best-track-archive) also calls for citing Knapp et al. (2010), DOI 10.1175/2009BAMS2755.1. [NOAA data policy](https://www.noaa.gov/office-education/outreach-communication/faq). [DataMeet Maps](https://github.com/datameet/maps) supplied the national outline (CC BY 4.0) and districts (CC BY 2.5 India). India Geodata filtered the archive, connected positions and computed intersections.

## Rebuild

Install `requirements-constituency-data.txt` and decompress the source archive. From the repository root run

```sh
python scripts/build-india-storms.py ibtracs-ni-source.csv output docs/cyclones/tracks.json
```

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/cyclones/)
