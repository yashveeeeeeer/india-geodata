const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { checkDate } = require('../docs/assets/js/historical-states.js');
const root = path.join(__dirname, '..');
const registry = JSON.parse(fs.readFileSync(path.join(root, 'docs/historical-states/registry.json')));

test('Uttaranchal changes on the notified day, not the census year or original notification', () => {
  assert.match(checkDate(registry, '2000-11-08').nameNote, /not yet/);
  assert.match(checkDate(registry, '2000-11-09').nameNote, /separate state/);
  assert.equal(checkDate(registry, '2000-11-01').lastEvent.id, 'chhattisgarh-2000');
  assert.equal(checkDate(registry, '2000-11-09').lastEvent.id, 'uttaranchal-2000');
  assert.equal(checkDate(registry, '2000-11-15').lastEvent.id, 'jharkhand-2000');
});
test('renaming and unsupported dates never return an invented geometry or nearest snapshot', () => {
  assert.match(checkDate(registry, '2007-01-01').nameNote, /not a boundary change/);
  for (const date of ['1941-01-01', '1971-03-01', '2000-11-09', '2001-03-01', '2014-06-02', '2019-10-31', '2026-11-29']) {
    const result = checkDate(registry, date);
    assert.equal(result.exactGeometryAvailable, false);
    assert.equal(result.snapshotYear, null);
  }
  assert.equal(checkDate(registry, '2001-02-29').valid, false);
  assert.equal(checkDate(registry, '').valid, false);
});
test('registry separates legal intervals from the geometry inventory and stays in sync with Jekyll', () => {
  assert.deepEqual(registry, JSON.parse(fs.readFileSync(path.join(root, 'docs/_data/historical_state_versions.json'))));
  assert.equal(registry.snapshots.length, 7);
  assert.equal(registry.events.length, 9);
  const u = registry.entity_intervals.find(item => item.id === 'uttaranchal');
  assert.equal(u.valid_from, '2000-11-09'); assert.equal(u.valid_to, '2007-01-01');
  assert.equal(u.geometry_id, null);
  for (const snapshot of registry.snapshots) {
    assert.equal(snapshot.valid_from, null); assert.equal(snapshot.valid_to, null);
    assert.match(snapshot.sha256, /^[a-f0-9]{64}$/);
  }
});

test('Goa statehood has its legal date and never selects a census map as a 1987 boundary', () => {
  const before = checkDate(registry, '1987-05-29');
  const after = checkDate(registry, '1987-05-30');
  assert.equal(before.nextEvent.id, 'goa-statehood-1987');
  assert.equal(after.lastEvent.id, 'goa-statehood-1987');
  assert.equal(after.exactGeometryAvailable, false);
  assert.equal(after.snapshotYear, null);
  assert.equal(after.lastEvent.geometry_id, null);
  assert.equal(registry.snapshots.some(s => s.year === 1987), false);
  assert.match(after.lastEvent.source_url, /Reorganisation_Act.pdf$/);
});
test('inspection keeps unassigned territory and exposes the displaced Delhi records', () => {
  const report = JSON.parse(fs.readFileSync(path.join(root, 'data/census/historical/snapshot-inspection.json')));
  for (const snapshot of report.snapshots) assert.ok(snapshot.dissolve_source_symmetric_difference_km2 < 1e-6);
  const s = report.snapshots.find(item => item.year === 2001);
  assert.equal(s.rows, 594); assert.equal(s.null_group_rows, 1);
  assert.ok(s.named_groups_uncovered_source_area_km2 > 1500);
  const delhi = s.groups.find(group => group.source_label === 'Delhi');
  assert.ok(delhi.bounds[3] < 17);
  const probe = s.placement_probes.find(item => item.place === 'New Delhi IMD station');
  assert.deepEqual(probe.matched_labels, [null]);
});

test('the approximate state edition is separate and never replaces original archives', () => {
  const snapshots = registry.snapshots;
  assert.equal(snapshots.filter(item => item.state_gis).length, 1);
  const edition = snapshots.find(item => item.year === 2001).state_gis;
  assert.equal(edition.valid_from, null);
  assert.equal(edition.valid_to, null);
  assert.match(edition.summary, /28 states and 7 union territories/);
  assert.match(edition.label, /approximated/);
  assert.deepEqual(Object.keys(edition.downloads).sort(), ['geojson', 'gpkg', 'parquet']);
  for (const item of snapshots) {
    for (const [format, url] of Object.entries(item.downloads)) {
      assert.equal(url, `https://github.com/yashveeeeeeer/india-geodata/releases/download/census/historical/India-State-Districts-${item.year}.${format}`);
    }
  }
  for (const file of edition.files) {
    assert.match(file.sha256, /^[a-f0-9]{64}$/);
    assert.ok(file.size_bytes > 1000000);
    assert.equal(edition.downloads[file.format], file.url);
  }
});
