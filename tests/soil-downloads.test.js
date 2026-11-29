const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '..');
const read = file => JSON.parse(fs.readFileSync(path.join(root, file), 'utf8'));
const data = read('docs/_data/soil_national.json');

test('six depth choices open the corresponding verified national raster', () => {
  const nodes = {};
  const document = { getElementById(id) {
    return nodes[id] || (nodes[id] = { value: '', hidden: true, textContent: '', events: {},
      addEventListener(name, fn) { this.events[name] = fn; },
      removeAttribute(name) { delete this[name]; }
    });
  } };
  document.getElementById('soilData').textContent = JSON.stringify(data);
  vm.runInNewContext(fs.readFileSync(path.join(root, 'docs/assets/js/soil-downloads.js'), 'utf8'), { document });
  assert.equal(nodes.soilPicker.hidden, false);
  assert.equal(nodes.soilDownload.hidden, true);
  assert.deepEqual(data.files.map(f => f.depth), ['0-5cm', '5-15cm', '15-30cm', '30-60cm', '60-100cm', '100-200cm']);
  const checks = read('data/environment/soil-bulk-density/national-verification.json');
  const meta = read('data/environment/soil-bulk-density/metadata.json');
  assert.equal(checks.passed, true);
  for (const file of data.files) {
    nodes.soilDepth.value = file.depth;
    nodes.soilDepth.events.change();
    assert.equal(nodes.soilDownload.hidden, false);
    assert.equal(nodes.soilDownload.href, file.url);
    assert.equal(file.url.split('/').pop(), `india-bulk-density-${file.depth}.tif`);
    const verified = checks.files.find(f => f.file === file.filename);
    assert.equal(file.sha256, verified.sha256);
    assert.equal(file.size_bytes, verified.bytes);
    assert.equal(meta.files.find(f => f.filename === file.filename).sha256, verified.sha256);
    assert.deepEqual(verified.bands, ['mean', 'median', 'q05', 'q95']);
    assert.ok(verified.valid_pixels.every(n => n > 1000000));
  }
  nodes.soilDepth.value = '';
  nodes.soilDepth.events.change();
  assert.equal(nodes.soilDownload.hidden, true);
  assert.equal(nodes.soilDownload.href, undefined);
});
