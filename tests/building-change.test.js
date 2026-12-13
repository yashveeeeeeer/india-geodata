const test = require('node:test');
const assert = require('node:assert/strict');
const { years, regions, files } = require('../docs/building-change/series.json');
const metadata = require('../data/buildings/temporal/metadata.json');

test('each fixed Census district has a complete series with volume in cubic metres', () => {
  assert.deepEqual(years, [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023]);
  assert.equal(Object.keys(regions).length, 640);
  assert.equal(metadata.validation.district.rows, 640 * years.length);
  for (const [id, region] of Object.entries(regions)) {
    assert.match(id, /^district-census2011:\d{3}$/);
    assert(region.name && region.state);
    assert.equal(region.series.length, years.length);
    for (const values of region.series) {
      assert.equal(values.length, 3);
      assert(values.every(n => Number.isSafeInteger(n) && n >= 0));
      assert.equal(values[2] % 10, 0);
    }
  }
  // Direct masked reads for the 2016 Pune district, including the volume conversion.
  assert.deepEqual(regions['district-census2011:521'].series[0], [2026963, 281685439, 223977998 * 10]);
});

test('each year links three original threshold 0.4 rasters with explicit units', () => {
  assert.equal(files.length, years.length * 3);
  for (const year of years) {
    for (const [metric, stem, multiplier] of [
      ['count', 'count', 1], ['surface_m2', 'surface', 1], ['volume_m3', 'volume', 10]
    ]) {
      const file = files.find(item => item.year === year && item.metric === metric);
      assert.equal(file.multiplier, multiplier);
      assert.equal(file.url, 'https://data.worldpop.org/repo/prj/Google_OBT_v2_5/v1/T_0_4/IND/' +
        stem + '/ind_buildings_' + stem + '_' + year + '_glv2_5_t0_4_C_100m_v1.tif');
      assert(file.size_bytes > 0);
    }
  }
});
