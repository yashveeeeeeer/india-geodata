# District-Level Nighttime Lights (VIIRS)

Annual nighttime light statistics for **641 Indian districts** across **35 states and Union Territories**, derived from NOAA VIIRS Day/Night Band satellite imagery. Covers **2012–2024** (13 years of annual composites).

Nighttime lights serve as a widely-used proxy for economic activity, urbanization, electrification, and infrastructure development at sub-national scales.

## Files

### In this directory (small files)

| File | Format | Size | Description |
|------|--------|------|-------------|
| `nightlights_district_panel.csv` | CSV | 1.5 MB | Panel dataset -- 8,333 observations (641 districts × 13 years) |
| `india-nightlights-timelapse.gif` | GIF | 796 KB | Animated visualization of nightlight changes |

### Annual district maps

Choose one file per year. Each original and its cleaned copy contain the same 641 observations. Across 2012 to 2024 the panel has 8,333 district-year records. The header is separate.

The cleaned copies repair a ring self-intersection in Cuddalore, Tamil Nadu (district 617) at 79.7757113°E, 11.8375731°N. The two polygon parts retain their original boundary and extent. No radiance or pixel values changed. The originals keep their filenames and URLs.

| Year | Original | Cleaned |
| --- | --- | --- |
| 2012 | [Original GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/nightlights_districts_2012.geojson) | [Cleaned GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/cleaned-nightlights_districts_2012.geojson) |
| 2013 | [Original GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/nightlights_districts_2013.geojson) | [Cleaned GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/cleaned-nightlights_districts_2013.geojson) |
| 2014 | [Original GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/nightlights_districts_2014.geojson) | [Cleaned GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/cleaned-nightlights_districts_2014.geojson) |
| 2015 | [Original GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/nightlights_districts_2015.geojson) | [Cleaned GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/cleaned-nightlights_districts_2015.geojson) |
| 2016 | [Original GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/nightlights_districts_2016.geojson) | [Cleaned GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/cleaned-nightlights_districts_2016.geojson) |
| 2017 | [Original GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/nightlights_districts_2017.geojson) | [Cleaned GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/cleaned-nightlights_districts_2017.geojson) |
| 2018 | [Original GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/nightlights_districts_2018.geojson) | [Cleaned GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/cleaned-nightlights_districts_2018.geojson) |
| 2019 | [Original GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/nightlights_districts_2019.geojson) | [Cleaned GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/cleaned-nightlights_districts_2019.geojson) |
| 2020 | [Original GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/nightlights_districts_2020.geojson) | [Cleaned GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/cleaned-nightlights_districts_2020.geojson) |
| 2021 | [Original GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/nightlights_districts_2021.geojson) | [Cleaned GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/cleaned-nightlights_districts_2021.geojson) |
| 2022 | [Original GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/nightlights_districts_2022.geojson) | [Cleaned GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/cleaned-nightlights_districts_2022.geojson) |
| 2023 | [Original GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/nightlights_districts_2023.geojson) | [Cleaned GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/cleaned-nightlights_districts_2023.geojson) |
| 2024 | [Original GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/nightlights_districts_2024.geojson) | [Cleaned GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/remote-sensing/nightlights/cleaned-nightlights_districts_2024.geojson) |

The [metadata](metadata.json) records both sets of SHA-256 values. With Python 3.12, Shapely 2.2.0 and GEOS 3.14.1, put the original files in a directory named source. From the repository root, run the following commands with a fresh output directory.

    python scripts/check_viirs_districts.py source checked
    python -m unittest discover -s tests -p test_viirs_districts.py

**Download:**

```bash
gh release download remote-sensing/nightlights --repo yashveeeeeeer/india-geodata
```

## Attributes

| Column | Type | Description |
|--------|------|-------------|
| `district_id` | string | Census 2011 district code |
| `district_name` | string | District name |
| `state_name` | string | State or Union Territory |
| `year` | integer | Year of observation (2012–2024) |
| `mean` | float | Mean nightlight radiance (nW/cm²/sr) |
| `median` | float | Median nightlight radiance |
| `sum` | float | Total radiance -- proxy for economic activity |
| `min` | float | Minimum nightlight radiance |
| `max` | float | Maximum nightlight radiance |
| `std` | float | Standard deviation of radiance |
| `valid_pixel_count` | float | Number of valid satellite pixels in district |
| `log1p_mean` | float | log(1 + mean) for econometric use |
| `log1p_median` | float | log(1 + median) for econometric use |

## Usage notes

- **Prefer `median` over `mean`** -- less sensitive to outliers like gas flares or transient light sources.
- **Use `sum`** to measure total light output for a district (correlates with GDP).
- **Log-transformed columns** (`log1p_mean`, `log1p_median`) are provided for right-skewed distributions in regression models.
- **Check `valid_pixel_count`** as a data quality diagnostic -- low counts may indicate cloud cover or missing data.
- District boundaries follow **Census 2011** definitions. These can be joined with other india-geodata datasets using `district_id`.

## Data source

- **Satellite**: NOAA VIIRS DNB (Visible Infrared Imaging Radiometer Suite -- Day/Night Band)
- **Product**: Monthly composites (VCMCFG), aggregated to annual median
- **Resolution**: 1000 metres
- **Band**: `avg_rad` (average radiance in nW/cm²/sr)
- **Boundaries**: DataMeet Census 2011 district shapefiles
- **Pipeline**: [india-district-nightlights-viirs](https://github.com/yashveeeeeer/india-district-nightlights-viirs)

## Related resources

- [DMSP + VIIRS harmonized panel](../nightlights-dmsp-viirs/) -- the same 641 districts back to 1992, with DMSP and VIIRS put on one scale.
- [Development Data Lab's SHRUG](https://www.devdatalab.org/shrug_download/) -- provides pre-built nightlight data (DMSP 1992–2013 and VIIRS 2012–2021) across 500,000+ villages and 8,000 towns.

## License

MIT License (pipeline code). Satellite data governed by NOAA/EOG terms. District boundaries under CC BY 4.0 (DataMeet).

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/nightlights-viirs/)
