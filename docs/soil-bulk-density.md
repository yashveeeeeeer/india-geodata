---
layout: default
title: Soil bulk density by coordinate
description: Extract ISRIC SoilGrids bulk density at Indian coordinates, choose a depth, and keep prediction uncertainty.
permalink: /soil-bulk-density/
---

# Soil bulk density by coordinate

Modelled **fine-earth bulk density** from ISRIC SoilGrids 2.0, at 250 m. This is one interpretation of soil density. Choose the depth you need; these are predictions, not field measurements.

| Depth | Example coordinate CSV | Example GeoTIFFs |
| --- | --- | --- |
| 0-5 cm | [CSV](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/examples-0-5cm.csv) | [ZIP](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/rasters-0-5cm.zip) |
| 5-15 cm | [CSV](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/examples-5-15cm.csv) | [ZIP](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/rasters-5-15cm.zip) |
| 15-30 cm | [CSV](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/examples-15-30cm.csv) | [ZIP](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/rasters-15-30cm.zip) |
| 30-60 cm | [CSV](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/examples-30-60cm.csv) | [ZIP](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/rasters-30-60cm.zip) |
| 60-100 cm | [CSV](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/examples-60-100cm.csv) | [ZIP](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/rasters-60-100cm.zip) |
| 100-200 cm | [CSV](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/examples-100-200cm.csv) | [ZIP](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/rasters-100-200cm.zip) |

Each download includes mean, median and the 5th/95th percentiles. CSVs cover five demonstration coordinates, including two nodata checks. Raster examples cover a small area around 77 E, 28 N. **These are examples, not a complete India download.**

CSV density is **g/cm³**. Raster integers are **cg/cm³: divide by 100**. Blank CSV values and raster `-32768` mean no prediction. Keep the uncertainty interval. Raster coordinates use the native Homolosine grid.

## Use your own locations

Use the [Python extractor and instructions](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/environment/soil-bulk-density#extract-your-coordinates) with a `longitude,latitude` CSV. Choose one or several depths, or explicitly select all six. A regional downloader and India download size check are included.

[All-depth example CSV](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/india-example-bulk-density.csv) · [Example input](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/example-points.csv) · [Source hashes and checks](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/environment/soil-bulk-density)

Source: [ISRIC SoilGrids 2.0](https://maps.isric.org/generated/soilgrids/bdod.html), checked 29 November 2026; source files identify output RUN03. This is not an annual series. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Original values are extracted and unit-converted; source attribution and uncertainty are retained. The separate [FAO soil map]({{ '/' | relative_url }}#env-soil) describes soil classes.
