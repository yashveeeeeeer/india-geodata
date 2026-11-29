---
layout: default
title: India soil bulk density GIS
description: Download India-wide 250 m SoilGrids bulk density GeoTIFFs at six depths, with prediction uncertainty.
permalink: /soil-bulk-density/
---

<article class="methods-note container soil-page" markdown="1">

# India soil bulk density

India-wide **250 m GeoTIFFs** from ISRIC SoilGrids 2.0. Six depths, with mean, median and the 5th/95th percentiles in each file. These are modelled fine-earth bulk density, not field measurements.

<div id="soilPicker" class="transit-picker" hidden>
  <label for="soilDepth">Depth below the surface</label>
  <select id="soilDepth"><option value="">Choose a depth</option>{% for file in site.data.soil_national.files %}<option value="{{ file.depth }}">{{ file.label }}</option>{% endfor %}</select>
  <p id="soilDetails" aria-live="polite"></p>
  <a id="soilDownload" class="btn btn-download" hidden>Download GeoTIFF</a>
</div>

| Depth | India GeoTIFF | Size |
| --- | --- | --- |
{% for file in site.data.soil_national.files %}| {{ file.label }} | [Download]({{ file.url }}) | {{ file.size }} |
{% endfor %}

Open in QGIS, ArcGIS, R or Python. **Band 1: mean; 2: median; 3: q05; 4: q95.** Raster integers are cg/cm³: divide by **100** for g/cm³. The q05-q95 interval describes prediction uncertainty. `-32768` means no prediction.

Files retain the native Homolosine WGS84 grid. They are clipped to the existing DataMeet SOI outline, including island groups; source gaps remain. SoilGrids 2.0 / RUN03 is a static model, not a 2026 measurement. Download snapshot: 29 November 2026.

[Checksums]({{ site.data.soil_national.checksums_url }}) · [Verification report]({{ site.data.soil_national.verification_url }}) · [Source records and code](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/environment/soil-bulk-density)

## Extract coordinates

The [Python extractor](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/environment/soil-bulk-density#extract-your-coordinates) accepts a `longitude,latitude` CSV. The earlier [example CSV](https://github.com/yashveeeeeeer/india-geodata/raw/main/data/environment/soil-bulk-density/india-example-bulk-density.csv) and small raster examples remain available.

Source: [ISRIC SoilGrids 2.0](https://maps.isric.org/generated/soilgrids/bdod.html), [Poggio et al. (2021)](https://doi.org/10.5194/soil-7-217-2021). Country outline: [DataMeet](https://github.com/datameet/maps). [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes: country clipping and lossless GeoTIFF packaging; base-grid values are unchanged.

</article>
<style>.soil-page [hidden]{display:none!important}.soil-page table{width:100%;border-collapse:collapse;margin:1rem 0}.soil-page td,.soil-page th{text-align:left;padding:.5rem;border-bottom:1px solid #ddd}</style>

<script id="soilData" type="application/json">{{ site.data.soil_national | jsonify }}</script>
<script src="{{ site.baseurl }}/assets/js/soil-downloads.js?v=1" defer></script>
