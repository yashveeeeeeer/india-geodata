# District Crop Area, Production and Yield

[India Data Portal](https://ckan.indiadataportal.com/dataset/area-production-yield-apy) reports district crop statistics from the Directorate of Economics and Statistics, Ministry of Agriculture & Farmers Welfare. This release uses the Crop Wise Area Production Yield table. The portal’s UPAg series uses different units and is excluded.

- `crop-seasons.csv` retains Kharif, Rabi, Summer, Winter, Autumn and Whole Year. `crop-totals.csv` contains the source rows labelled Total. Adding the two files can count the same output twice.
- Join on both `state_code` and `district_code`. The [LGD districts](https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/LGD_Districts.parquet) provide a reference map for reporting coverage. District boundaries and codes can change over time. The polygons do not reconstruct historical boundaries.
- The files preserve the published area, production, yield and unit fields. Check commodity units before comparing crops, especially coconuts and fibre crops. In 5,009 rows production is missing and the source reports zero yield. `yield_if_reported` is blank for those rows. The original `yield` is unchanged.

Ministry of Agriculture & Farmers Welfare via India Data Portal, Indian School of Business. The portal lists the [Open Data Commons Attribution License](https://opendatacommons.org/licenses/by/1-0/). Its [catalogue API](https://ckan.indiadataportal.com/api/3/action/package_show?id=area-production-yield-apy) also reports `isopen=false`. India Geodata split the source rows, flagged missing production and added the district coverage map. The source ZIP preserves the original CSV.

## Rebuild

Extract `des-source.zip` and put `LGD_Districts.parquet` alongside the CSV in `source/`. From the repository root, install `requirements-constituency-data.txt` and use a separate empty output directory.

```sh
python scripts/build-district-crops.py source out
```

All 455,359 rows reconcile to the two tables. All 740 code pairs matched the LGD layer. Eight reference geometries needed repair and are flagged in the GeoPackage.

[Dataset guide, downloads and source terms](https://yashveeeeeeer.github.io/india-geodata/datasets/economy-district-crops/)
