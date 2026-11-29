const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const core = require('../docs/assets/js/mining-core.js');
const root = path.join(__dirname, '..');
const directory = path.join(root, 'data/environment/mining/ugi');

test('published inventories, IDs, validity flags and field whitelists agree with validation', () => {
  const validation = JSON.parse(fs.readFileSync(path.join(directory, 'publication-validation.json')));
  assert.equal(validation.total_records, 39675);
  for (const layer of validation.layers) {
    const data = JSON.parse(fs.readFileSync(path.join(directory, layer.key + '.geojson')));
    const features = core.validate(data, layer.key);
    assert.equal(features.length, layer.records);
    assert.deepEqual(features.filter(f => !f.properties.source_geometry_valid).map(f => f.properties.gid), layer.source_invalid_gids);
    const fields = [...layer.retained_source_fields, 'source_geometry_valid'].sort();
    for (const feature of features) {
      assert.deepEqual(Object.keys(feature.properties).sort(), fields);
      const bounds = core.bounds(feature.geometry);
      assert.ok(bounds.every(Number.isFinite));
      assert.ok(bounds[0] <= bounds[2] && bounds[1] <= bounds[3]);
    }
    assert.throws(() => core.validate({ ...data, features: features.slice(1) }, layer.key));
  }
});

test('polygon inspection handles holes and either ring orientation', () => {
  const outer = [[70, 20], [74, 20], [74, 24], [70, 24], [70, 20]];
  const hole = [[71, 21], [71, 23], [73, 23], [73, 21], [71, 21]];
  for (const rings of [[outer, hole], [outer.slice().reverse(), hole.slice().reverse()]]) {
    const geometry = { type: 'MultiPolygon', coordinates: [rings] };
    assert.equal(core.contains(geometry, core.project([70.5, 20.5])), true);
    assert.equal(core.contains(geometry, core.project([72, 22])), false);
    assert.equal(core.contains(geometry, core.project([75, 22])), false);
  }
});

test('district filtering preserves null groups and handles duplicate district names across states', () => {
  const features = [
    { properties: { state: ' State A ', district: 'shared' } },
    { properties: { state: 'STATE B', district: 'Shared' } },
    { properties: { state: 'State A', district: null } }
  ];
  assert.deepEqual(core.choices(features, 'district', 'STATE A'), ['SHARED', 'UNASSIGNED']);
  assert.equal(features.filter(f => core.matches(f.properties, 'STATE A', 'SHARED')).length, 1);
  assert.equal(features.filter(f => core.matches(f.properties, '', 'SHARED')).length, 2);
  assert.equal(features.filter(f => core.matches(f.properties, 'STATE A', 'UNASSIGNED')).length, 1);
});

test('direct downloads exist, hashes match and older Maus assets stay unchanged', () => {
  const metadata = JSON.parse(fs.readFileSync(path.join(directory, 'metadata.json')));
  assert.equal(metadata.license.id, 'Terms unverified');
  for (const file of metadata.files) {
    const bytes = fs.readFileSync(path.join(directory, file.filename));
    assert.equal(bytes.length, file.bytes);
    assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'), file.sha256);
  }
  const html = fs.readFileSync(path.join(root, 'docs/mining/index.html'), 'utf8');
  const urls = [...html.matchAll(/href="https:\/\/github.com\/yashveeeeeeer\/india-geodata\/raw\/main\/([^"]+)"/g)];
  assert.ok(urls.length >= 10);
  urls.forEach(match => assert.ok(fs.existsSync(path.join(root, match[1])), match[1]));
  for (const [extension, hash] of Object.entries({ gpkg: 'd42f5d13ba7c5d79295169d21bde0628e4d4825d7a30ed46d0074b1f0f1e5bf0', geojson: '6000598b63070de9820fdbb7c0d0628623c8438c9861b94d8f153d73f0bce202' })) {
    assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(directory, '..', 'india_mining_polygons_maus_v2_2019.' + extension))).digest('hex'), hash);
  }
});
