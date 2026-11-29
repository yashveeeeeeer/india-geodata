const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '..');
const data = JSON.parse(fs.readFileSync(path.join(root, 'docs/grid-urban/editions.json'), 'utf8'));
const source = fs.readFileSync(path.join(root, 'docs/assets/js/grid-urban-downloads.js'), 'utf8');

function picker(hash = '', input = data) {
  const nodes = {}, events = {};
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
  document.getElementById('gridData').textContent = JSON.stringify(input);
  document.getElementById('gridCollection').value = 'energy-power-grid';
  const location = { hash };
  vm.runInNewContext(source, { document, location, window: { addEventListener(name, handler) { events[name] = handler; } },
    history: { replaceState(a, b, value) { location.hash = value; } } });
  return { nodes, location, events };
}

test('all dated files have the correct selector, credits, coverage and CSV default', () => {
  for (const edition of data.editions) {
    const { nodes, location } = picker('#' + edition.id);
    assert.equal(nodes.gridCollection.value, edition.collection);
    assert.equal(nodes.gridVersion.value, edition.id);
    assert.equal(nodes.gridCoverage.textContent, edition.coverage_note);
    assert.equal(nodes.gridCredit.textContent, edition.credit);
    assert.equal(nodes.gridLicense.href, edition.license_url);
    assert.equal(nodes.gridSource.href, edition.source_url);
    assert.match(nodes.gridFormat.children[0].textContent, /^CSV/);
    assert.equal(nodes.gridDownload.href, edition.downloads[0].url);
    for (const [i, file] of edition.downloads.entries()) {
      nodes.gridFormat.change(String(i));
      assert.equal(nodes.gridDownload.href, file.url);
      assert.equal(location.hash, '#' + edition.id);
    }
  }
});

test('older dates stay selectable, collection links choose newest and hash navigation works', () => {
  const old = data.editions.find(e => e.collection === 'energy-power-grid');
  const newer = { ...old, id: 'future-test-edition', snapshot_date: '2030-01-01', version: '2030-01-01' };
  const input = { editions: [...data.editions, newer] };
  const { nodes, location, events } = picker('#energy-power-grid', input);
  assert.equal(nodes.gridVersion.value, newer.id);
  nodes.gridVersion.change(old.id);
  assert.equal(nodes.gridVersion.value, old.id);
  nodes.gridCollection.change('urban-settlement-extents');
  assert.equal(nodes.gridDownload.href, data.editions.find(e => e.collection === 'urban-settlement-extents').downloads[0].url);
  location.hash = '#' + old.id;
  events.hashchange();
  assert.equal(nodes.gridCollection.value, 'energy-power-grid');
  assert.equal(nodes.gridVersion.value, old.id);
});

test('public metadata agrees, editions are unique, and row accounting reconciles', () => {
  assert.deepEqual(data, JSON.parse(fs.readFileSync(path.join(root, 'docs/_data/grid_urban_editions.json'), 'utf8')));
  assert.equal(new Set(data.editions.map(e => e.id)).size, data.editions.length);
  const urls = data.editions.flatMap(e => e.downloads.map(f => f.url));
  assert.equal(new Set(urls).size, urls.length);
  for (const edition of data.editions) {
    const report = edition.validation;
    assert.equal(report.published_invalid_geometries, 0);
    assert.equal(report.published_duplicate_ids, 0);
    assert.equal(report.published_features, edition.feature_count);
    assert.equal(report.input_features, report.published_features + (report.excluded_count || report.other_countries_excluded || 0));
    if (edition.collection === 'urban-settlement-extents' && edition.layer !== 'town-clusters') {
      assert.equal(report.reference_epoch, 2025);
      assert.equal(report.themes.length, 14);
      for (const theme of report.themes) assert.equal(theme.rows, edition.feature_count);
    }
    for (const file of edition.downloads) {
      assert.match(file.sha256, /^[a-f0-9]{64}$/);
      assert.ok(file.filename.includes(edition.snapshot_date));
      assert.ok(file.bytes > 0 && !file.url.includes('/latest/'));
    }
  }
});

test('smaller towns are a separate layer, retain dates and reset to CSV', () => {
  const town = data.editions.find(e => e.layer === 'town-clusters');
  assert.ok(town);
  const { nodes } = picker('#' + town.id);
  assert.equal(nodes.gridLayer.value, 'town-clusters');
  assert.equal(nodes.gridLayerLabel.hidden, false);
  assert.ok(nodes.gridVersion.children.every(o => data.editions.find(e => e.id === o.value).layer === 'town-clusters'));
  nodes.gridFormat.change('2');
  nodes.gridLayer.change('urban-centres');
  assert.equal(nodes.gridFormat.value, '0');
  assert.equal(nodes.gridVersion.children.length, data.editions.filter(e => e.collection === town.collection && !e.layer).length);
  nodes.gridCollection.change('energy-power-grid');
  assert.equal(nodes.gridLayerLabel.hidden, true);
  assert.equal(nodes.gridFormat.value, '0');
});

test('revised power scope sorts first for the same source date and keeps the original', () => {
  const original = data.editions.find(e => e.collection === 'energy-power-grid' && e.snapshot_date === '2026-11-27' && !e.edition_revision);
  const revised = { ...original, id: 'revised-power-test', edition_revision: 2, version: '2026-11-27 · v2 (minor lines included)' };
  const input = { editions: [original, revised] };
  const { nodes } = picker('#energy-power-grid', input);
  assert.equal(nodes.gridVersion.value, revised.id);
  assert.equal(nodes.gridVersion.children.length, 2);
  nodes.gridFormat.change('2');
  nodes.gridVersion.change(original.id);
  assert.equal(nodes.gridFormat.value, '0');
  assert.equal(nodes.gridDownload.href, original.downloads[0].url);
});


test('both HTML dataset options match the edition registry', () => {
  const html = fs.readFileSync(path.join(root, 'docs/grid-urban/index.html'), 'utf8');
  for (const collection of new Set(data.editions.map(e => e.collection))) {
    assert.ok(html.includes('value="' + collection + '"'));
  }
  assert.ok(html.includes('grid_urban_editions'));
});
