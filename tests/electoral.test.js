const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '..');
const payload = JSON.parse(fs.readFileSync(path.join(root, 'docs/electoral/editions.json'), 'utf8'));
const source = fs.readFileSync(path.join(root, 'docs/assets/js/electoral.js'), 'utf8');

function picker(hash = '') {
  const nodes = {};
  function element() {
    return { value: '', textContent: '', hidden: true, children: [], events: {},
      replaceChildren() { this.children = []; this.value = ''; },
      appendChild(child) { this.children.push(child); if (this.children.length === 1) this.value = child.value; },
      addEventListener(name, callback) { this.events[name] = callback; },
      change(value) { this.value = value; this.events.change(); }
    };
  }
  const document = {
    getElementById(id) { return nodes[id] || (nodes[id] = element()); },
    createElement() { return element(); }
  };
  document.getElementById('boundaryData').textContent = JSON.stringify(payload);
  document.getElementById('boundaryLevel').value = 'AC';
  const location = { hash };
  vm.runInNewContext(source, { document, location,
    window: { addEventListener() {} },
    history: { replaceState(a, b, value) { location.hash = value; } }
  });
  return { nodes, location };
}

test('every edition and format resolves to its own download, source and coverage note', () => {
  const { nodes, location } = picker();
  assert.equal(nodes.boundaryPicker.hidden, false);
  assert.equal(nodes.boundarySelection.hidden, true, 'no version is silently recommended');
  for (const edition of payload.editions) {
    nodes.boundaryLevel.change(edition.level);
    nodes.boundaryRegion.change(edition.region);
    assert.ok(nodes.boundaryVersion.children.some(o => o.value === edition.id));
    nodes.boundaryVersion.change(edition.id);
    assert.equal(nodes.boundarySelection.hidden, false);
    assert.equal(nodes.boundaryCaution.textContent, edition.caution);
    assert.equal(location.hash, '#' + edition.id);
    edition.downloads.forEach((download, i) => {
      nodes.boundaryFormat.change(String(i));
      assert.equal(nodes.boundaryDownload.href, download.url);
      assert.equal(nodes.boundarySource.href, edition.source_url);
      assert.equal(nodes.boundaryLicense.href, edition.license_url || edition.source_url);
    });
  }
  nodes.boundaryLevel.change('AC');
  assert.equal(nodes.boundarySelection.hidden, true, 'changing filters hides a stale download');
});

test('shareable version links restore the right level, region and file', () => {
  for (const edition of payload.editions) {
    const { nodes } = picker('#' + edition.id);
    assert.equal(nodes.boundaryLevel.value, edition.level);
    assert.equal(nodes.boundaryRegion.value, edition.region);
    assert.equal(nodes.boundaryVersion.value, edition.id);
    assert.equal(nodes.boundaryDownload.href, edition.downloads[0].url);
  }
  assert.equal(picker('#unknown').nodes.boundarySelection.hidden, true);
});

test('published index and validation agree, including non-seat regions', () => {
  const jekyll = JSON.parse(fs.readFileSync(path.join(root, 'docs/_data/electoral_editions.json'), 'utf8'));
  const report = JSON.parse(fs.readFileSync(path.join(root, 'docs/electoral/validation.json'), 'utf8'));
  assert.deepEqual(jekyll, payload);
  assert.equal(new Set(payload.editions.map(e => e.id)).size, payload.editions.length);
  for (const edition of payload.editions) {
    assert.ok(edition.caution && edition.source_url && edition.license && edition.vintage);
    for (const [key, value] of Object.entries(edition.validation)) assert.deepEqual(value, report.editions[edition.id][key]);
    for (const file of edition.downloads) {
      assert.match(file.url, /^https:\/\//);
      assert.match(file.sha256, /^[a-f0-9]{64}$/);
      assert.ok(file.bytes > 0);
    }
  }
  assert.equal(report.editions['india-pc-2024'].display_only_features, 2);
  assert.equal(report.editions['jk-ac-2022'].display_only_features, 1);
  assert.equal(report.editions['sikkim-ac-2024'].features, 31);
  const sikkim = payload.editions.find(e => e.id === 'sikkim-ac-2024');
  assert.deepEqual(sikkim.nonterritorial_constituencies, [{
    number: 32, name: 'Sangha', geometry: null,
    geometry_status: 'not_applicable_nonterritorial',
    source_url: 'https://ceo.sikkim.gov.in/Home/ElectionLinkDesc?EID=10013'
  }]);
  assert.equal(report.eci_state_files.length, 65);
});
