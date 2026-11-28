const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '..');
const payload = JSON.parse(fs.readFileSync(path.join(root, 'docs/_data/electoral_results.json'), 'utf8'));
const source = fs.readFileSync(path.join(root, 'docs/assets/js/electoral-results.js'), 'utf8');

function picker(hash = '') {
  const nodes = {};
  function element() {
    return { value: '', hidden: true, textContent: '', children: [], events: {},
      replaceChildren() { this.children = []; this.value = ''; },
      appendChild(child) { this.children.push(child); if (this.children.length === 1) this.value = child.value; },
      addEventListener(name, fn) { this.events[name] = fn; },
      change(value) { this.value = value; this.events.change(); }
    };
  }
  const document = { getElementById(id) { return nodes[id] || (nodes[id] = element()); }, createElement: element };
  document.getElementById('resultsData').textContent = JSON.stringify(payload);
  const location = { hash, pathname: '/india-geodata/electoral/results/', search: '' };
  const events = {};
  vm.runInNewContext(source, { document, location,
    window: { addEventListener(name, fn) { events[name] = fn; } },
    history: { replaceState(a, b, value) { location.hash = value.startsWith('#') ? value : ''; } }
  });
  return { nodes, location, events };
}

test('all five collections and every file resolve through their actual filters', () => {
  const { nodes, location } = picker();
  assert.equal(nodes.resultsPicker.hidden, false);
  assert.equal(nodes.resultsSelection.hidden, true);
  assert.equal(payload.collections.length, 5);
  for (const collection of payload.collections) {
    for (const file of collection.files) {
      nodes.resultsCollection.change(collection.name);
      nodes.resultsKind.change(file.download_kind);
      nodes.resultsElection.change(file.election_type);
      nodes.resultsRegion.change(file.region);
      nodes.resultsEdition.change(file.edition);
      assert.ok(nodes.resultsFile.children.some(option => option.value === file.id));
      nodes.resultsFile.change(file.id);
      assert.equal(nodes.resultsDownload.href, file.download_url);
      assert.equal(nodes.resultsNote.textContent, (file.coverage_note || '').split('.')[0]);
      assert.equal(nodes.resultsMetadata.href, collection.metadata_url);
      assert.equal(nodes.resultsLicense.href, file.terms_url || collection.license.url);
      assert.ok(nodes.resultsCoverage.textContent.includes(file.region));
      assert.equal(nodes.resultsSelection.hidden, false);
      assert.equal(location.hash, '#' + file.id);
    }
  }
  nodes.resultsCollection.change('');
  assert.equal(nodes.resultsSelection.hidden, true, 'a stale download is hidden when cleared');
});

test('file and collection hashes restore the right selection; back navigation handles unknown hashes', () => {
  for (const collection of payload.collections) {
    assert.equal(picker('#' + collection.name).nodes.resultsCollection.value, collection.name);
    for (const file of collection.files) {
      const { nodes } = picker('#' + file.id);
      assert.equal(nodes.resultsDownload.href, file.download_url);
      assert.equal(nodes.resultsElection.value, file.election_type);
      assert.equal(nodes.resultsRegion.value, file.region);
      assert.equal(nodes.resultsEdition.value, file.edition);
    }
  }
  const { nodes, location, events } = picker('#' + payload.collections[0].files[0].id);
  location.hash = '#unknown'; events.hashchange();
  assert.equal(nodes.resultsSelection.hidden, true);
});

test('picker metadata and manifests match canonical records; every download has provenance and a digest', () => {
  const ids = new Set();
  for (const collection of payload.collections) {
    const directory = path.join(root, 'data/electoral/results', collection.collection_id);
    const canonical = JSON.parse(fs.readFileSync(path.join(directory, 'metadata.json'), 'utf8'));
    assert.deepEqual(collection, canonical);
    assert.deepEqual(JSON.parse(fs.readFileSync(path.join(directory, 'manifest.json'), 'utf8')).files, collection.files);
    assert.ok(collection.sources.length && collection.citation && collection.terms_summary && collection.limitations.length);
    assert.ok(collection.join_guidance && collection.checked_on);
    for (const file of collection.files) {
      assert.ok(!ids.has(file.id)); ids.add(file.id);
      assert.match(file.download_url, /^https:\/\/github\.com\/yashveeeeeeer\/india-geodata\/releases\/download\//);
      assert.match(file.sha256, /^[a-f0-9]{64}$/);
      assert.match(file.source_url, /^https:\/\//);
      assert.ok(file.size_bytes > 0 && file.region && file.edition && file.election_type);
      assert.equal(file.download_url.split('/').at(-1), encodeURIComponent(file.filename));
      assert.ok(fs.readFileSync(path.join(directory, 'SHA256SUMS'), 'utf8').includes(file.sha256 + '  ' + file.filename));
    }
  }
  assert.equal(ids.size, 22);
  for (const slug of ['tcpd','bhavnani']) {
    const collection=payload.collections.find(c => c.collection_id===slug);
    const complete=collection.files.find(f => f.table_role==='complete_contests');
    const audit=JSON.parse(fs.readFileSync(path.join(root,'data/electoral/results',slug,'csv-audit.json'),'utf8'));
    assert.equal(complete.download_kind,'CSV results');
    assert.equal(complete.row_count,audit.contests);
    assert.equal(complete.sha256,audit.csv.sha256);
    assert.equal(complete.coordinate_system,null);
  }
  const sage = payload.collections.find(c => c.collection_id === 'sage');
  assert.equal(sage.files.find(f => f.filename === 'sage-india-returns-v5.parquet').row_count, 14730288);
  assert.equal(sage.files.find(f => f.filename === 'sage-india-geometries-v5.parquet').coordinate_system, 'EPSG:3857');
  assert.equal(sage.files.find(f => f.download_kind === 'GIS data').row_count, 658615);
  const sageCsv = sage.files.find(f => f.id === 'sage-csv');
  const sageAudit = JSON.parse(fs.readFileSync(path.join(root, 'data/electoral/results/sage/csv-audit.json'), 'utf8'));
  assert.equal(sageCsv.download_kind, 'CSV results');
  assert.equal(sageCsv.format, 'csv.gz');
  assert.equal(sageCsv.row_count, 14730288);
  assert.equal(sageCsv.station_count, 1020235);
  assert.equal(sageCsv.located_station_count, 658615);
  assert.equal(sageCsv.join_key, 'station_id');
  assert.equal(sageCsv.sha256, sageAudit.csv.sha256);
  assert.equal(sageAudit.validation.all_rows_and_cells_roundtrip_equal, true);
  const eci = payload.collections.find(c => c.collection_id === 'eci');
  assert.equal(eci.files.find(f => f.derived).row_count, 542);
  assert.ok(eci.limitations.some(text => text.includes('Surat')));
});

test('direct-download fallback, navigation and metadata export use the same index', () => {
  const page = fs.readFileSync(path.join(root, 'docs/electoral/results/index.html'), 'utf8');
  assert.ok(page.includes('for collection in site.data.electoral_results.collections'));
  assert.ok(page.includes('file.download_url | escape'));
  assert.ok(page.includes('csv_files | concat: gis_files | concat: other_files'));
  assert.ok(page.includes('collection.credit_short | escape'));
  assert.ok(!page.includes('Credits, metadata &amp; checks'));
  assert.ok(!page.includes('resultsChecksum'));
  assert.ok(page.includes('aria-current="page">Results &amp; votes'));
  assert.ok(fs.readFileSync(path.join(root, 'docs/electoral/results/catalog.json'), 'utf8').includes('site.data.electoral_results | jsonify'));
  assert.ok(fs.readFileSync(path.join(root, 'docs/electoral/index.html'), 'utf8').includes('/electoral/results/'));
});

test('all five collections default to CSV, followed by GIS; originals remain selectable', () => {
  for (const collection of payload.collections) {
    const { nodes } = picker('#' + collection.name);
    const csv = collection.files.find(file => file.format === 'csv' || file.format === 'csv.gz');
    assert.ok(csv, collection.name + ' must offer a CSV');
    assert.equal(nodes.resultsFile.value, csv.id);
    const kinds = nodes.resultsKind.children;
    const gisIndex = kinds.findIndex(option => option.value === 'GIS data');
    assert.equal(kinds[gisIndex].textContent, collection.collection_id === 'sage' ? 'GIS points' : 'GIS boundaries');
    for (const file of collection.files.filter(file => file.format === 'csv' || file.format === 'csv.gz')) {
      assert.ok(kinds.findIndex(option => option.value === file.download_kind) < gisIndex);
    }
    assert.ok(collection.files.some(f => f.download_kind === 'Original data'));
    assert.equal(collection.files[0].coordinate_system, 'EPSG:4326');
    assert.ok(collection.files[0].coverage_note);
  }
});
