const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '..');
const data = JSON.parse(fs.readFileSync(path.join(root, 'docs/polygons/editions.json'), 'utf8'));
const source = fs.readFileSync(path.join(root, 'docs/assets/js/polygon-downloads.js'), 'utf8');

function picker(hash = '') {
  const nodes = {};
  function element() {
    return { value: '', textContent: '', hidden: true, children: [], events: {},
      replaceChildren() { this.children = []; this.value = ''; },
      appendChild(child) { this.children.push(child); if (this.children.length === 1) this.value = child.value; },
      addEventListener(name, callback) { this.events[name] = callback; },
      removeAttribute(name) { delete this[name]; },
      change(value) { this.value = value; this.events.change(); }
    };
  }
  const document = { getElementById(id) { return nodes[id] || (nodes[id] = element()); }, createElement: element };
  document.getElementById('polygonData').textContent = JSON.stringify(data);
  document.getElementById('polygonCollection').value = 'env-landuse';
  const location = { hash };
  vm.runInNewContext(source, { document, location, window: { addEventListener() {} },
    history: { replaceState(a, b, value) { location.hash = value; } } });
  return { nodes, location };
}

test('every dated edition and format resolves to its own immutable file and credits', () => {
  for (const edition of data.editions) {
    const { nodes, location } = picker('#' + edition.id);
    assert.equal(nodes.polygonCollection.value, edition.collection);
    assert.equal(nodes.polygonTheme.value, edition.theme);
    assert.equal(nodes.polygonVersion.value, edition.id);
    assert.equal(nodes.polygonCoverage.textContent, edition.coverage_note);
    assert.equal(nodes.polygonLicense.href, edition.license_url);
    assert.equal(nodes.polygonSource.href, edition.source_url);
    for (const [i, file] of edition.downloads.entries()) {
      nodes.polygonFormat.change(String(i));
      assert.equal(nodes.polygonDownload.href, file.url);
      assert.equal(location.hash, '#' + edition.id);
    }
  }
});

test('collection links select latest available edition and keep older dates selectable', () => {
  for (const collection of ['env-landuse', 'healthcare-facilities']) {
    const { nodes } = picker('#' + collection);
    assert.equal(nodes.polygonCollection.value, collection);
    for (const theme of nodes.polygonTheme.children.map(o => o.value)) {
      nodes.polygonTheme.change(theme);
      const editions = data.editions.filter(e => e.collection === collection && e.theme === theme);
      assert.equal(nodes.polygonVersion.children.length, editions.length);
      const newest = [...editions].sort((a, b) => (b.snapshot_date || '').localeCompare(a.snapshot_date || ''))[0];
      assert.equal(nodes.polygonVersion.value, newest.id);
      assert.equal(nodes.polygonDownload.href, newest.downloads[0].url);
      if (newest.snapshot_date) assert.match(nodes.polygonFormat.children[0].textContent, /^CSV/);
    }
    nodes.polygonCollection.change(collection === 'env-landuse' ? 'healthcare-facilities' : 'env-landuse');
    const selection = data.editions.find(e => e.id === nodes.polygonVersion.value);
    assert.equal(selection.collection, nodes.polygonCollection.value);
  }
});

test('index has no repeated entries, downloads or unchanged-content versions', () => {
  const jekyll = JSON.parse(fs.readFileSync(path.join(root, 'docs/_data/polygon_editions.json'), 'utf8'));
  assert.deepEqual(data, jekyll);
  assert.equal(new Set(data.editions.map(e => e.id)).size, data.editions.length);
  const urls = data.editions.flatMap(e => e.downloads.map(f => f.url));
  assert.equal(new Set(urls).size, urls.length);
  const dated = data.editions.filter(e => e.content_sha256);
  const contents = dated.map(e => e.theme + ':' + e.content_sha256);
  assert.equal(new Set(contents).size, contents.length);
  for (const edition of dated) {
    assert.equal(edition.validation.published_duplicate_geometries, 0);
    assert.equal(edition.validation.published_invalid_geometries, 0);
    const report = edition.validation;
    const excluded = ['invalid_or_nonpolygon_excluded', 'outside_country_outline_excluded',
      'existing_coverage_excluded', 'conflicting_source_id_rows_excluded',
      'duplicate_geometry_rows_removed', 'other_theme_geometry_excluded'];
    assert.equal(excluded.reduce((sum, key) => sum + report[key], report.published_features), report.input_features);
    for (const file of edition.downloads) {
      assert.ok(!file.url.includes('latest'));
      assert.ok(file.filename.includes(edition.snapshot_date));
      assert.match(file.sha256, /^[a-f0-9]{64}$/);
      assert.ok(file.bytes > 0);
    }
  }
});
