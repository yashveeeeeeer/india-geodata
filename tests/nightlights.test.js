const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '..');
const indexDirectory = process.env.NIGHTLIGHTS_TEST_INDEX || path.join(root, 'docs/nightlights');
const read = name => JSON.parse(fs.readFileSync(path.join(indexDirectory, name), 'utf8'));

async function picker(hash = '') {
  const nodes = {};
  const location = { hash };
  const events = {};
  function element() {
    return { value: '', textContent: '', hidden: true, children: [], events: {}, attributes: {},
      replaceChildren() { this.children = []; this.value = ''; },
      appendChild(child) { this.children.push(child); if (this.children.length === 1) this.value = child.value; },
      addEventListener(name, callback) { this.events[name] = callback; },
      setAttribute(name, value) { this.attributes[name] = value; },
      removeAttribute(name) { delete this.attributes[name]; if (name === 'href') delete this.href; },
      change(value) { this.value = value; this.events.change(); }
    };
  }
  const document = { getElementById(id) { return nodes[id] || (nodes[id] = element()); }, createElement: element };
  document.getElementById('nightlightsGeography').value = 'ac';
  document.getElementById('nightlightsProduct').value = 'harmonized';
  document.getElementById('nightlightsFormat').value = 'csv';
  vm.runInNewContext(fs.readFileSync(path.join(root, 'docs/assets/js/nightlights.js'), 'utf8'), {
    document, location, URLSearchParams,
    window: { addEventListener(name, fn) { events[name] = fn; } },
    history: { replaceState(a, b, hash) { location.hash = hash; } },
    fetch: async (name, options) => {
      assert.equal(options.cache, 'no-cache', 'Revalidate indexes for returning visitors');
      return { ok: true, json: async () => read(name) };
    }
  });
  await new Promise(resolve => setImmediate(resolve));
  nodes.location = location;
  nodes.navigate = hash => { location.hash = hash; events.hashchange(); };
  return nodes;
}

test('district links and every product and format survive sharing', async () => {
  for (const product of ['harmonized', 'dmsp', 'viirs', 'viirs-monthly-2026', 'viirs-partial-2026']) {
    const nodes = await picker('#geography=district&edition=district-census2011&product=' + product + '&format=parquet');
    assert.equal(nodes.nightlightsGeography.value, 'district');
    assert.equal(nodes.nightlightsProduct.value, product);
    assert.equal(nodes['earlier-district-harmonized'].hidden, product !== 'harmonized');
    assert.equal(nodes.nightlightsFormat.value, 'parquet');
    assert.ok(nodes.nightlightsDownload.href.includes('district'));
    nodes.nightlightsFormat.change('csv');
    const restored = await picker(nodes.location.hash);
    assert.equal(restored.nightlightsDownload.href, nodes.nightlightsDownload.href);
    nodes.navigate('#earlier-district-harmonized');
    assert.equal(nodes.nightlightsGeography.value, 'district');
    assert.equal(nodes['earlier-district-harmonized'].hidden, false);
    nodes.navigate('#geography=bad&edition=bad&product=bad&format=bad');
    assert.equal(nodes.nightlightsGeography.value, 'ac');
    assert.equal(nodes['earlier-district-harmonized'].hidden, true);
    assert.equal(nodes.nightlightsFormat.value, 'csv');
  }
});

test('picker selects every indexed file with its edition, period and checksum', async () => {
  const nodes = await picker();
  assert.equal(nodes.nightlightsPicker.hidden, false);
  for (const file of read('downloads.json')) {
    nodes.nightlightsGeography.change(file.geography);
    assert.ok(nodes.nightlightsEdition.children.some(o => o.value === file.boundary_edition));
    nodes.nightlightsEdition.change(file.boundary_edition);
    nodes.nightlightsProduct.change(file.product);
    nodes.nightlightsFormat.change(file.file.split('.').at(-1));
    assert.equal(nodes.nightlightsDownload.href, file.url);
    assert.equal(nodes['earlier-district-harmonized'].hidden, file.geography !== 'district' || file.product !== 'harmonized');
    assert.equal(nodes.nightlightsChecksum.textContent, file.sha256);
    const boundary = read('boundary-editions.json').editions.find(e => e.id === file.boundary_edition);
    if (boundary.region !== 'India') {
      const option = nodes.nightlightsEdition.children.find(o => o.value === file.boundary_edition);
      assert.ok(option.textContent.startsWith(boundary.region + ' · '));
      assert.ok(nodes.nightlightsTitle.textContent.startsWith(boundary.region + ' · '));
    }
    if (file.partial_year) {
      assert.match(nodes.nightlightsTitle.textContent, /partial-year/);
      assert.ok(nodes.nightlightsTitle.textContent.includes(file.period_end));
    }
  }
});

test('picker removes stale downloads for both unresolved historical archives', async () => {
  const nodes = await picker();
  for (const edition of read('boundary-editions.json').editions.filter(e => !e.available)) {
    nodes.nightlightsGeography.change(edition.level.toLowerCase());
    nodes.nightlightsEdition.change(edition.id);
    assert.equal(nodes.nightlightsDownload.href, undefined);
    assert.equal(nodes.nightlightsDownload.attributes['aria-disabled'], 'true');
    assert.equal(nodes.nightlightsCaution.textContent, edition.reason);
    assert.equal(nodes.nightlightsChecksum.textContent, '');
  }
});

test('each usable boundary has all five products in CSV and Parquet', () => {
  const files = read('downloads.json');
  const editions = read('boundary-editions.json').editions;
  const products = ['dmsp', 'viirs', 'harmonized', 'viirs-monthly-2026', 'viirs-partial-2026'];
  assert.equal(files.length, editions.filter(e => e.available).length * 10);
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
  assert.equal(audit.new_annual_editions, 18);
  assert.equal(audit.annual_source_rasters, 115);
  assert.equal(audit.historical_pc_polygons_independently_checked, 338);
  assert.equal(audit.current_ac_polygons_independently_checked, 420);
  assert.equal(audit.months.length, 10);
  assert.equal(audit.months.at(-1), '2026-10');
  assert.equal(audit.partial_year, true);
  assert.ok(audit.independent_region_year_checks > 10000);
  assert.ok(audit.independent_region_month_checks > 1000);
});

test('historical additions preserve all 210 previously verified downloads', () => {
  const previous = read('previous-public-download-verification.json').checks.filter(r => r.file.startsWith('nightlights_'));
  assert.equal(previous.length, 210);
  const current = read('downloads.json');
  for (const old of previous) {
    const found = current.find(r => r.file === old.file);
    assert.ok(found);
    for (const field of ['url', 'sha256', 'bytes']) assert.equal(found[field], old[field]);
  }
  const audit = read('historical-validation.json');
  assert.equal(audit.publication_gate, 'passed');
  assert.equal(audit.boundary_checks, 348);
  assert.equal(audit.distinct_geometries, 189);
  assert.equal(audit.identical_geometry_reuses, 159);
  assert.equal(audit.new_data_files, 20);
  assert.equal(audit.independent_region_year_checks, 805);
  assert.equal(audit.independent_region_month_checks, 77);
});

test('retained historical subset preserves the 230 existing files and passes independent checks', () => {
  const previous = JSON.parse(fs.readFileSync(path.join(root, 'data/electoral/historical-review/remaining-31/baseline-downloads.json'), 'utf8'));
  const current = read('downloads.json');
  assert.equal(previous.length, 230);
  assert.deepEqual(current.slice(0, previous.length), previous);
  const added = current.filter(f => f.boundary_edition === 'historical-pc-retained-2004');
  assert.equal(added.length, 10);
  const report = read('retained-verification.json');
  assert.equal(report.publication_gate, 'passed');
  assert.equal(report.geometry_reuses, 7);
  assert.equal(report.verified_reference_year, 2004);
  assert.equal(report.independent_annual_checks, 805);
  assert.equal(report.independent_monthly_and_partial_checks, 77);
});

test('Goa adds only reviewed research data and preserves all 250 previous records', () => {
  const evidence = path.join(root, 'data/electoral/historical-review/goa-2004');
  const previous = JSON.parse(fs.readFileSync(path.join(evidence, 'baseline-downloads.json'), 'utf8'));
  const current = read('downloads.json');
  assert.equal(previous.length, 250);
  assert.deepEqual(current.slice(0, 250), previous);
  const added = current.filter(f => f.boundary_edition === 'historical-pc-goa-2004');
  assert.equal(added.length, 10);
  const report = read('goa-verification.json');
  assert.equal(report.publication_gate, 'passed_for_approximate_research_use');
  assert.equal(report.new_geometry_regions, 2);
  assert.equal(report.unchanged_editions_rebuilt, 0);
  assert.equal(report.independent_annual_polygon_checks, 230);
  assert.equal(report.independent_monthly_and_partial_checks, 22);
  assert.equal(report.geometry_review.geometry_review, 'passed_research_screening');
  assert.equal(report.geometry_review.held_out_registration_residual_metres.length, 3);
  const remote = read('goa-public-verification.json');
  assert.equal(remote.all_checks_passed, true);
  assert.equal(remote.files, 27);
  for (const file of [...report.boundaries, ...added]) {
    const check = remote.checks.find(c => c.url === file.url);
    assert.ok(check);
    assert.equal(check.sha256, file.sha256);
    assert.equal(check.bytes, file.bytes);
    assert.equal(check.credentials_used, false);
  }
});

test('Daman and Diu includes reviewed detached territory and preserves all 260 previous files', () => {
  const evidence = path.join(root, 'data/electoral/historical-review/daman-diu-2004');
  const previous = JSON.parse(fs.readFileSync(path.join(evidence, 'baseline-downloads.json'), 'utf8'));
  const current = read('downloads.json');
  assert.equal(previous.length, 260);
  assert.deepEqual(current.slice(0, 260), previous);
  const added = current.filter(f => f.boundary_edition === 'historical-pc-daman-diu-2004');
  assert.equal(added.length, 10);
  const report = read('daman-diu-verification.json');
  assert.equal(report.publication_gate, 'passed_for_approximate_research_use');
  assert.equal(report.new_geometry_regions, 1);
  assert.equal(report.unchanged_editions_rebuilt, 0);
  assert.equal(report.independent_annual_polygon_checks, 115);
  assert.equal(report.independent_monthly_and_partial_checks, 11);
  assert.equal(report.geometry_review.components.length, 4);
  assert.equal(report.geometry_review.boundary_samples.length, 66);
  assert.deepEqual(report.geometry_review.simbor_coastal_polygons_covered, [7084, 7085, 7086, 7087, 7088, 7089, 7090]);
  const remote = read('daman-diu-public-verification.json');
  assert.equal(remote.all_checks_passed, true);
  assert.equal(remote.files, 32);
  for (const file of [...report.boundaries, ...added]) {
    const check = remote.checks.find(c => c.url === file.url);
    assert.ok(check);
    assert.equal(check.sha256, file.sha256);
    assert.equal(check.bytes, file.bytes);
    assert.equal(check.credentials_used, false);
  }
  const sensitivity = read('daman-diu-footprint-sensitivity.json');
  assert.equal(sensitivity.rows, 126);
  assert.equal(sensitivity.old_regions_recomputed, 0);
});

test('Delhi adds only two coarse research seats and preserves all 290 previous records', () => {
  const evidence = path.join(root, 'data/electoral/historical-review/source-verification-2026-11-29');
  const report = name => JSON.parse(fs.readFileSync(path.join(evidence, name), 'utf8'));
  const previous = report('delhi--baseline-downloads.json');
  const current = read('downloads.json');
  assert.equal(previous.length, 290);
  assert.deepEqual(current.slice(0, 290), previous);
  const id = 'historical-pc-delhi-2004-coarse-research';
  const added = current.filter(f => f.boundary_edition === id);
  assert.equal(added.length, 10);
  assert.deepEqual(current.slice(290, 300), added);
  const edition = read('boundary-editions.json').editions.find(e => e.id === id);
  assert.equal(edition.label, '2004 -- Outer/East Delhi research (2 PCs)');
  assert.equal(edition.rows, 2);
  assert.equal(edition.validation.source_datum_verified, false);
  assert.equal(edition.validation.fine_polling_area_splits_verified, false);
  assert.equal(edition.validation.exact_polling_area_extent_verified, false);
  assert.equal(edition.validation.diagnostic_is_accuracy_estimate, false);
  for (const text of ['Coarse', 'unverified', '2.37 km', '99 sq km']) assert.ok(edition.caution.includes(text));
  assert.match(edition.license, /archive license undocumented/);
  assert.ok(edition.source_url.endsWith('/data/electoral/parliamentary-constituencies/eci-statewise'));
  const verified = report('delhi--nightlights-verification.json');
  const geometry = report('delhi--geometry-verification.json');
  const independent = report('delhi-independent--repository-audit.json');
  assert.deepEqual(geometry.pc_numbers, [3, 4]);
  assert.equal(geometry.source_datum_verified, false);
  assert.equal(geometry.fine_polling_area_splits_verified, false);
  assert.equal(geometry.source_coordinates_unchanged, true);
  assert.equal(verified.independent_annual_polygon_checks, 230);
  assert.equal(verified.independent_monthly_and_partial_checks, 22);
  assert.equal(verified.license_scope.source_terms_resolved, false);
  assert.equal(verified.license_scope.grants_new_license, false);
  assert.equal(verified.unchanged_editions_rebuilt, 0);
  assert.equal(verified.geometry_metadata_and_source_flags, 'preserved');
  assert.equal(verified.csv_parquet_all_columns_roundtrip, 'passed');
  assert.equal(independent.status, 'passed_for_two_coarse_research_footprints');
  assert.equal(independent.annual_source_count, 115);
  assert.equal(independent.annual_polygon_checks, 230);
  assert.equal(independent.monthly_and_partial_polygon_checks, 22);
  assert.equal(independent.annual_checks.length + independent.monthly_checks.length, 252);
  assert.equal(independent.geometry.prepared_geometry_sha256, edition.prepared_sha256);
  assert.equal(geometry.prepared_geometry_sha256, edition.prepared_sha256);
  assert.deepEqual(added, verified.files);
  for (const file of added) {
    const rows = {dmsp: 68, viirs: 28, harmonized: 68, 'viirs-monthly-2026': 20, 'viirs-partial-2026': 2};
    assert.equal(file.rows, rows[file.product]);
  }
});

test('Jammu retains its repair and uncertainty flags while preserving all 300 previous files', () => {
  const evidence = path.join(root, 'data/electoral/historical-review/source-verification-2026-11-29');
  const report = name => JSON.parse(fs.readFileSync(path.join(evidence, name), 'utf8'));
  const previous = report('jammu--baseline-downloads.json');
  const current = read('downloads.json');
  assert.equal(previous.length, 300);
  assert.deepEqual(current.slice(0, 300), previous);
  const id = 'historical-pc-jammu-research-2004';
  const added = current.filter(f => f.boundary_edition === id);
  assert.equal(added.length, 10);
  assert.deepEqual(current.slice(300, 310), added);
  const edition = read('boundary-editions.json').editions.find(e => e.id === id);
  assert.equal(edition.label, '2004 -- Jammu research (1 PC)');
  assert.equal(edition.rows, 1);
  assert.equal(edition.validation.geometry_repaired, true);
  assert.equal(edition.validation.exact_historical_extent_verified, false);
  assert.equal(edition.validation.exact_administered_boundary_verified, false);
  assert.equal(edition.validation.diagnostic_is_accuracy_estimate, false);
  for (const text of ['Coarse', 'unverified', '6.26 km']) assert.ok(edition.caution.includes(text));
  assert.match(edition.license, /CC BY-SA 2.5 India/);
  assert.match(edition.license, /Government Open Data License India/);
  const verified = report('jammu--nightlights-verification.json');
  const geometry = report('jammu--geometry-verification.json');
  const independent = report('jammu-independent--nightlights-verification.json');
  assert.deepEqual(geometry.pc_numbers, [6]);
  assert.equal(geometry.geometry_repaired, true);
  assert.equal(geometry.exact_historical_extent_verified, false);
  assert.equal(geometry.exact_administered_boundary_verified, false);
  assert.equal(geometry.source_coordinates_transformed, false);
  assert.equal(verified.independent_annual_polygon_checks, 115);
  assert.equal(verified.independent_monthly_and_partial_checks, 11);
  assert.equal(verified.license_scope.grants_new_license, false);
  assert.equal(verified.unchanged_editions_rebuilt, 0);
  assert.equal(verified.geometry_metadata_and_source_flags, 'preserved');
  assert.equal(verified.csv_parquet_all_columns_roundtrip, 'passed');
  assert.equal(independent.status, 'passed_for_one_coarse_jammu_research_footprint');
  assert.equal(independent.annual_polygon_checks, 115);
  assert.equal(independent.monthly_and_partial_polygon_checks, 11);
  assert.equal(independent.annual_checks.length + independent.monthly_checks.length, 126);
  assert.equal(independent.geometry.prepared_geometry_sha256, edition.prepared_sha256);
  assert.equal(geometry.prepared_geometry_sha256, edition.prepared_sha256);
  assert.deepEqual(added, verified.files);
  for (const file of added) {
    const rows = {dmsp: 34, viirs: 14, harmonized: 34, 'viirs-monthly-2026': 10, 'viirs-partial-2026': 1};
    assert.equal(file.rows, rows[file.product]);
  }
  const archive = read('boundary-editions.json').editions.find(e => e.id === 'eci-archive-pc');
  assert.match(archive.details, /529 of 543 historical identities: 516 reconstructed, 10 retained-framework and 3 coarse footprints/);
  assert.match(archive.details, /Two current-land island alternatives are counted separately/);
  const retained = read('boundary-editions.json').editions.find(e => e.id === 'historical-pc-jk-retained-2004');
  assert.match(retained.details, /Baramulla and Ladakh now have separate fixed-source alternatives; exact historical extents remain unverified/);
});

test('new research editions preserve all 310 earlier records and carry limited geometry claims', () => {
  const directory = path.join(root, 'data/electoral/historical-review/final-14-review');
  const evidence = name => JSON.parse(fs.readFileSync(path.join(directory, name), 'utf8'));
  const previous = evidence('baseline-downloads.json');
  const current = read('downloads.json');
  assert.equal(previous.length, 310);
  assert.deepEqual(current.slice(0, previous.length), previous);
  const electoral = JSON.parse(fs.readFileSync(path.join(root, 'docs/electoral/editions.json'), 'utf8'));
  for (const [key, count] of [['puducherry', 1], ['jk', 2], ['delhi', 7], ['islands', 2]]) {
    const verified = evidence(key + '-verification.json');
    const edition = electoral.editions.find(e => e.id === verified.boundary_edition.id);
    assert.ok(edition);
    assert.equal(edition.validation.features, count);
    assert.equal(edition.validation.exact_historical_extent_verified, false);
    assert.equal(edition.validation.seamless_historical_partition, false);
    assert.equal(verified.exact_or_certified_boundary_claim, false);
    assert.equal(verified.independent_annual_polygon_checks, 115 * count);
    assert.equal(verified.independent_monthly_and_partial_checks, 11 * count);
    assert.equal(verified.csv_parquet_all_columns_roundtrip, 'passed');
    assert.equal(verified.unchanged_editions_rebuilt, 0);
    assert.deepEqual(current.filter(f => f.boundary_edition === edition.id), verified.files);
  }
  const delhi = electoral.editions.find(e => e.id === 'historical-pc-delhi-whole-ac-proxy');
  assert.match(delhi.caution, /13 historical AC splits are unresolved; 3 of 42 place checks fail/);
});

test('panel-only research and approximated western seats retain their distinct scope', () => {
  const directory = path.join(root, 'data/electoral/historical-review/final-14-review');
  const evidence = name => JSON.parse(fs.readFileSync(path.join(directory, name), 'utf8'));
  const verified = evidence('eastern-verification.json');
  const electoral = JSON.parse(fs.readFileSync(path.join(root, 'docs/electoral/editions.json'), 'utf8'));
  assert.equal(verified.geometry_distributed, false);
  assert.equal(verified.rasters_recomputed, false);
  assert.equal(verified.independent_annual_polygon_checks, 230);
  assert.equal(verified.independent_monthly_partial_checks, 22);
  assert.equal(verified.all_252_audit_records_matched_to_exported_statistics, true);
  assert.ok(!electoral.editions.some(e => e.id === verified.edition_id));
  const edition = read('boundary-editions.json').editions.find(e => e.id === verified.edition_id);
  assert.equal(edition.boundary_download_available, false);
  assert.match(edition.caution, /panels only/);
  const assessment = evidence('seat-assessment.json');
  assert.equal(assessment.length, 14);
  assert.equal(new Set(assessment.map(s => s.state_code + ':' + s.pc_no)).size, 14);
  assert.equal(assessment.filter(s => s.boundary_download_available).length, 12);
  assert.equal(assessment.filter(s => s.nightlights_available).length, 14);
  assert.ok(assessment.every(s => s.exact_historical_boundary_verified === false));
  const western = assessment.filter(s => s.review_group === 'western');
  assert.deepEqual(western.map(s => s.pc_name).sort(), ['Garhwal', 'Tehri Garhwal']);
  assert.ok(western.every(s => s.boundary_download_available && s.nightlights_available && s.approximated));
});

test('western approximation preserves earlier downloads and publishes only its checked scope', () => {
  const directory = path.join(root, 'data/electoral/historical-review/western-approximation');
  const bytes = name => fs.readFileSync(path.join(directory, name));
  const evidence = name => JSON.parse(bytes(name));
  const current = read('downloads.json');
  const previous = evidence('baseline-downloads.json');
  assert.equal(previous.length, 360);
  assert.deepEqual(current.slice(0, 360), previous);
  const id = 'historical-pc-tehri-garhwal-approximated';
  const added = current.filter(f => f.boundary_edition === id);
  assert.equal(added.length, 10);
  assert.deepEqual(current.slice(360, 370), added);
  const edition = read('boundary-editions.json').editions.find(e => e.id === id);
  assert.equal(edition.rows, 2);
  assert.equal(edition.caution, 'Approximated.');
  assert.equal(edition.approximated, true);
  assert.equal(edition.validation.exact_historical_extent_verified, false);
  assert.equal(edition.validation.source_shell_partition_verified, true);
  const geometry = evidence('independent-geometry-checks.json');
  assert.equal(geometry.checks_passed, true);
  assert.equal(geometry.village_checks.length, 671);
  const verified = evidence('verification.json');
  assert.equal(verified.independent_annual_polygon_checks, 230);
  assert.equal(verified.independent_monthly_and_partial_checks, 22);
  assert.equal(verified.exact_or_certified_boundary_claim, false);
  assert.equal(verified.unchanged_editions_rebuilt, 0);
  assert.equal(verified.geometry_metadata_and_source_flags, 'preserved');
  assert.equal(verified.csv_parquet_all_columns_roundtrip, 'passed');
  assert.deepEqual(added, verified.files);
  for (const file of added) {
    const rows = {dmsp: 68, viirs: 28, harmonized: 68, 'viirs-monthly-2026': 20, 'viirs-partial-2026': 2};
    assert.equal(file.rows, rows[file.product]);
  }
  for (const name of ['docs/electoral/index.html', 'docs/nightlights/index.html']) {
    const html = fs.readFileSync(path.join(root, name), 'utf8');
    assert.match(html, /Tehri Garhwal \/ Garhwal(?:<\/a>)?: Approximated\./);
    assert.doesNotMatch(html, /verification pending/i);
  }
});
