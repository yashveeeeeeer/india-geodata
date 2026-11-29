# 2001 state framework -- approximated

35 state/UT polygons: 28 states and 7 union territories. This separate edition replaces the unusable Delhi placement in the original historical snapshot for state-level map representation. It is not a corrected district dataset or an exact-day boundary product.

[Choose a version](https://yashveeeeeeer.github.io/india-geodata/historical-states/) or download [GeoJSON](https://github.com/yashveeeeeeer/india-geodata/releases/download/historical-states-2001-2026-11-29/india-states-2001-approximated.geojson), [GeoPackage](https://github.com/yashveeeeeeer/india-geodata/releases/download/historical-states-2001-2026-11-29/india-states-2001-approximated.gpkg) or [GeoParquet](https://github.com/yashveeeeeeer/india-geodata/releases/download/historical-states-2001-2026-11-29/india-states-2001-approximated.parquet).

## Inputs and method

The existing [DataMeet Census 2001 district shapefile](../../../administrative/districts/census-2001/) supplies 33 state/UT outlines, dissolved by state code. Source code 99 is retained within Jammu and Kashmir as claimed territory, not counted as an extra census district. The source's 594 rows therefore do not mean 594 Census districts. Names follow the 2001 framework, including Uttaranchal, Orissa and Pondicherry.

The source Lakshadweep polygons are enlarged. Both island UTs instead reuse the previously reviewed [USGS/NASA SRTM land footprints](https://github.com/yashveeeeeeer/india-geodata/releases/tag/historical-pc-islands-srtm-2026-11), unchanged. Their February 2000 target, ancillary exceptions, Barren Island fill-date uncertainty and minor-islet omissions remain. These are land footprints, not marine boundaries or complete historical shorelines.

No new boundary was drawn or fitted. The original historical archives and existing download URLs are unchanged. All geometry validity dates remain null. The DataMeet edition was compiled in 2014; its individual survey dates are not established.

## Checks

[Independent verification](verification.json) reopens all three formats, checks identical geometries and attributes, validates all 35 features, verifies their source unions, measures interstate overlaps, and compares placement against separately sourced SOI state boundaries. SOI comparison is a current-coordinate check, not proof of historical line accuracy. The [official-map review](official-map-review.json) identifies the dated Census pages inspected, including Delhi's 2001 map. Prior island checks remain linked in [provenance](provenance.json).

The original unassigned Delhi outline is also displaced. A matching station point alone did not establish its accuracy. The replacement uses the existing district union, not a reassigned null label or a changed CRS tag.

## Reproduce

Run [the builder](../../../../scripts/build-historical-state-gis.py) with `--districts data/administrative/districts/census-2001/2001_Dist.shp`, `--islands historical-pc-islands-srtm-reference.parquet` and `--output OUTPUT`. Download the island input from the existing release above.

Then run [the independent verifier](../../../../scripts/verify-historical-state-gis.py) with those arguments plus `--soi SOI_States.parquet` and `--historical India-State-Districts-2001.parquet`. Python dependencies: GeoPandas, Shapely, PyArrow, Pyogrio and PyProj. The verifier repairs only negligible numerical defects in temporary projected comparison copies; the published geometries remain unchanged.

## Attribution and remaining scope

DataMeet India community, [district source](https://github.com/datameet/maps/tree/master/Districts/Census_2001), [CC BY 2.5 India](https://creativecommons.org/licenses/by/2.5/in/), as declared by the dataset-specific README. USGS/NASA/NGA SWBD and SRTM data are public domain. These terms do not relicense the older FLAME maps.

[Issue #87](https://github.com/yashveeeeeeer/india-geodata/issues/87) remains open for earlier editions, exact-date validity and complete historical coastlines. [48 source-record findings](remaining-source-findings.json) locate 46 unassigned rows and two Rameswaram-area misassignments. Candidate labels do not establish usable coordinates; those records have not been silently converted into verified GIS.
