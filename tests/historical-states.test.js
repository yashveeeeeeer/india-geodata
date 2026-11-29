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
  assert.equal(registry.events.length, 8);
  const u = registry.entity_intervals.find(item => item.id === 'uttaranchal');
  assert.equal(u.valid_from, '2000-11-09'); assert.equal(u.valid_to, '2007-01-01');
  assert.equal(u.geometry_id, null);
  for (const snapshot of registry.snapshots) {
    assert.equal(snapshot.valid_from, null); assert.equal(snapshot.valid_to, null);
    assert.match(snapshot.sha256, /^[a-f0-9]{64}$/);
  }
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
