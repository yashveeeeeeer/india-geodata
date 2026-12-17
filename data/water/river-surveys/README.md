# River Water Quality Surveys (Thoreau)

297 field surveys at 15 locations in the Ganga, Yamuna, Godavari and Hindon map groups. Includes medians for temperature, pH, conductivity, dissolved oxygen and turbidity.

## Downloads

| File | Records | Format | Size |
| --- | ---: | --- | ---: |
| [river-surveys.csv](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-river-surveys-2026-12/river-surveys.csv) | 297 | CSV | 78 KB |
| [river-surveys.gpkg.zip](https://github.com/yashveeeeeeer/india-geodata/releases/download/india-river-surveys-2026-12/river-surveys.gpkg.zip) | 297 | GeoPackage · ZIP | 47 KB |

## Reading the data

Each point is the sampled position nearest the median latitude and longitude of a survey. The source_url field opens its measurements. Counts ending in _n give the readings used for each median. Missing, nonnumeric and negative readings are excluded, as are pH values outside (0, 14] and temperatures above 55 °C. Two file dates disagree with the readings in Kolkata and Delhi. Those dates are blank and date_check records the conflict. Lake surveys are excluded.

## Checks

Matched 297 distinct source hashes and 15 locations. Removed 174 repeated rows within files, leaving 366,782 readings. Checked coordinates, dates and sample counts against the source CSVs. File names and source hashes identify the two records with uncertain dates.

[File sizes and SHA-256 checksums](metadata.json)

## Sources

- [Thoreau Watermaps](https://thoreau.uchicago.edu/thoreau-watermaps/)
- [Water-to-Cloud field programme](https://thoreau.uchicago.edu/about/)

## Terms

Survey summaries by India Geodata, CC BY 4.0. Original sensor files remain with Water-to-Cloud, University of Chicago Trust.

[Reuse terms](https://creativecommons.org/licenses/by/4.0/)

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/water-river-surveys/)
