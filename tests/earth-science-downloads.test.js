const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '..');
const data = JSON.parse(fs.readFileSync(path.join(root, 'docs/earth-science/editions.json'), 'utf8'));
const source = fs.readFileSync(path.join(root, 'docs/assets/js/earth-science-downloads.js'), 'utf8');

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
  document.getElementById('earthData').textContent = JSON.stringify(input);
  document.getElementById('earthCollection').value = 'water-glaciers';
  const location = { hash };
  vm.runInNewContext(source, { document, location, window: { addEventListener(name, handler) { events[name] = handler; } },
    history: { replaceState(a, b, value) { location.hash = value; } } });
  return { nodes, location, events };
}

test('all dated files have the correct selector, credits, coverage and CSV default', () => {
  for (const edition of data.editions) {
    const { nodes, location } = picker('#' + edition.id);
    assert.equal(nodes.earthCollection.value, edition.collection);
    assert.equal(nodes.earthVersion.value, edition.id);
    assert.equal(nodes.earthCoverage.textContent, edition.coverage_note);
    assert.equal(nodes.earthCredit.textContent, edition.credit);
    assert.equal(nodes.earthLicense.href, edition.license_url);
    assert.equal(nodes.earthSource.href, edition.source_url);
    assert.match(nodes.earthFormat.children[0].textContent, /^CSV/);
    assert.equal(nodes.earthDownload.href, edition.downloads[0].url);
    for (const [i, file] of edition.downloads.entries()) {
      nodes.earthFormat.change(String(i));
      assert.equal(nodes.earthDownload.href, file.url);
      assert.equal(location.hash, '#' + edition.id);
    }
  }
});

test('older dates stay selectable, collection links choose newest and hash navigation works', () => {
  const old = data.editions.find(e => e.collection === 'water-glaciers');
  const newer = { ...old, id: 'future-test-edition', snapshot_date: '2030-01-01', version: '2030-01-01' };
  const input = { editions: [...data.editions, newer] };
  const { nodes, location, events } = picker('#water-glaciers', input);
  assert.equal(nodes.earthVersion.value, newer.id);
  nodes.earthVersion.change(old.id);
  assert.equal(nodes.earthVersion.value, old.id);
  nodes.earthCollection.change('env-earthquakes');
  assert.equal(nodes.earthDownload.href, data.editions.find(e => e.collection === 'env-earthquakes').downloads[0].url);
  location.hash = '#' + old.id;
  events.hashchange();
  assert.equal(nodes.earthCollection.value, 'water-glaciers');
  assert.equal(nodes.earthVersion.value, old.id);
});

test('public metadata agrees, editions are unique, and row accounting reconciles', () => {
  assert.deepEqual(data, JSON.parse(fs.readFileSync(path.join(root, 'docs/_data/earth_science_editions.json'), 'utf8')));
  assert.equal(new Set(data.editions.map(e => e.id)).size, data.editions.length);
  const urls = data.editions.flatMap(e => e.downloads.map(f => f.url));
  assert.equal(new Set(urls).size, urls.length);
  for (const edition of data.editions) {
    const report = edition.validation;
    assert.equal(report.published_invalid_geometries, 0);
    assert.equal(report.published_duplicate_ids, 0);
    assert.equal(report.published_features, edition.feature_count);
    assert.equal(report.input_features, report.published_features + report.identical_id_duplicates_removed + report.invalid_geometry_excluded + report.outside_india_outline_excluded);
    for (const file of edition.downloads) {
      assert.match(file.sha256, /^[a-f0-9]{64}$/);
      assert.ok(file.filename.includes(edition.snapshot_date));
      assert.ok(file.bytes > 0 && !file.url.includes('/latest/'));
    }
  }
});
