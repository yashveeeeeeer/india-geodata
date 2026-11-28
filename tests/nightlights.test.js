const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.join(__dirname, '..');
const read = name => JSON.parse(fs.readFileSync(path.join(root, 'docs/nightlights', name), 'utf8'));

test('each usable boundary has all five products in CSV and Parquet', () => {
  const files = read('downloads.json');
  const editions = read('boundary-editions.json').editions;
  const products = ['dmsp', 'viirs', 'harmonized', 'viirs-monthly-2026', 'viirs-partial-2026'];
  assert.equal(editions.filter(e => e.available).length, 20);
  assert.equal(files.length, 200);
  const keys = files.map(f => [f.boundary_edition, f.product, f.file.split('.').at(-1)].join('|'));
  assert.equal(new Set(keys).size, files.length);
  for (const edition of editions) {
    const found = files.filter(f => f.boundary_edition === edition.id);
    if (!edition.available) {
      assert.equal(found.length, 0);
      assert.match(edition.reason, /CRS/);
      continue;
    }
    for (const product of products) {
      for (const format of ['csv', 'parquet']) {
        const file = found.find(f => f.product === product && f.file.endsWith('.' + format));
        assert.ok(file, `${edition.id} ${product} ${format}`);
        assert.match(file.sha256, /^[a-f0-9]{64}$/);
        assert.match(file.url, /^https:\/\/github.com\/yashveeeeeeer\/india-geodata\/releases\/download\//);
        assert.ok(file.bytes > 0 && file.rows > 0);
        if (product.startsWith('viirs-')) {
          assert.equal(file.partial_year, true);
          assert.equal(file.period_start, '2026-01-01');
          assert.equal(file.period_end, '2026-10-31');
        }
      }
    }
  }
});

test('previously shared annual download URLs and checksums are preserved', () => {
  const previous = read('original-downloads.json');
  const current = read('downloads.json');
  assert.equal(previous.length, 18);
  for (const old of previous) {
    const found = current.find(f => f.file === old.file);
    assert.ok(found);
    for (const field of ['url', 'sha256', 'bytes', 'rows']) assert.equal(found[field], old[field]);
  }
});

test('release checks cover the complete annual and partial-year extension', () => {
  const audit = read('extension-validation.json');
  assert.equal(audit.publication_gate, 'passed');
  assert.equal(audit.new_annual_editions, 17);
  assert.equal(audit.annual_source_rasters, 115);
  assert.equal(audit.months.length, 10);
  assert.equal(audit.months.at(-1), '2026-10');
  assert.equal(audit.partial_year, true);
  assert.ok(audit.independent_region_year_checks > 10000);
  assert.ok(audit.independent_region_month_checks > 1000);
});
