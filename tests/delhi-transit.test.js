const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '..');
const data = JSON.parse(fs.readFileSync(path.join(root, 'docs/_data/delhi_transit.json'), 'utf8'));

test('every network and file choice points to its verified release asset', () => {
  const nodes = {};
  function element() {
    return { value: '', textContent: '', children: [], events: {}, hidden: true,
      replaceChildren() { this.children = []; this.value = ''; },
      appendChild(child) { this.children.push(child); if (this.children.length === 1) this.value = child.value; },
      addEventListener(name, fn) { this.events[name] = fn; },
      change(value) { this.value = value; this.events.change(); }
    };
  }
  const document = { getElementById(id) { return nodes[id] || (nodes[id] = element()); }, createElement: element };
  document.getElementById('transitData').textContent = JSON.stringify(data);
  document.getElementById('transitNetwork').value = 'bus';
  vm.runInNewContext(fs.readFileSync(path.join(root, 'docs/assets/js/delhi-transit.js'), 'utf8'), { document });
  assert.equal(nodes.transitPicker.hidden, false);
  for (const network of data.networks) {
    nodes.transitNetwork.change(network.id);
    assert.equal(nodes.transitFile.children.length, network.files.length);
    for (const file of network.files) {
      nodes.transitFile.change(file.filename);
      assert.equal(nodes.transitDownload.href, file.url);
      assert.match(file.url, /^https:\/\/github\.com\/yashveeeeeeer\/india-geodata\/releases\/download\/delhi-transit-gis-2026-11-29\//);
      assert.ok(nodes.transitDetails.textContent.includes(file.sha256));
      assert.equal(file.sha256.length, 64);
    }
  }
});

test('downloads match metadata and preserve snapshot limitations', () => {
  const meta = JSON.parse(fs.readFileSync(path.join(root, 'data/transport/delhi-source-guide/metadata.json'), 'utf8'));
  const verification = JSON.parse(fs.readFileSync(path.join(root, 'data/transport/delhi-source-guide/verification.json'), 'utf8'));
  for (const network of data.networks) {
    assert.equal(network.stops, verification.feeds[network.id].counts.stops);
    assert.equal(network.routes, verification.feeds[network.id].routes_with_geometry);
    for (const file of network.files) {
      const entry = meta.files.find(item => item.filename === file.filename);
      assert.equal(entry.sha256, file.sha256);
      assert.equal(entry.size_bytes, file.size_bytes);
    }
    assert.ok(network.files.some(file => file.format === 'gpkg'));
    assert.ok(network.files.some(file => file.format === 'geojson'));
  }
  assert.match(data.networks.find(n => n.id === 'metro').note, /2019-2025/);
  assert.match(data.networks.find(n => n.id === 'bus').note, /not a service guarantee/);
  const html = fs.readFileSync(path.join(root, 'docs/projects/delhi-transit/index.html'), 'utf8');
  assert.match(html, /for file in network.files/); // Static download links work without JavaScript.
  assert.match(html, /single_point_source_shape/);
});
