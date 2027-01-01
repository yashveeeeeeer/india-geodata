const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const core = require('../docs/assets/js/aq-data.js');
const read = file => JSON.parse(fs.readFileSync(path.join(__dirname, '../docs/projects/air-quality/data', file), 'utf8'));

test('real Delhi and Haryana downloads use the map grouping, including Aya Nagar', () => {
  const coverage = read('coverage.json'), stations = read('stations.json');
  const m = read('daily/PM2.5-2026.json'), day = '2026-11-28';
  const values = Object.fromEntries(m.stations.map((sid,i) => [sid,m.v[m.t.indexOf(day)][i]]));
  assert.equal(coverage.stationUnit.site_108.state, '7');
  assert.equal(coverage.stationUnit.site_108.district, null);
  assert.equal(coverage.stationUnit.site_108.spatial_state, '6');
  const map = core.aggregate(values, coverage, 'state');
  const table = { [day]: Object.fromEntries(Object.entries(values).map(([sid,v]) => [sid, { 'PM2.5': v }])) };
  const rows = core.exportRows(table, coverage, stations, ['PM2.5'], 'state');
  for (const [id,name] of [['7','Delhi'],['6','Haryana']]) {
    const row = rows.find(row => row[1] === name);
    assert.equal(row[2], Math.round(map[id].v * 100) / 100);
    assert.equal(row[3], map[id].monitors);
    assert.equal(row[4], map[id].cities);
  }
  assert.equal(values.site_108, 148.3);
  // Pusa DPCC and Sector 11 each have two registry IDs on this name-only day.
  for (const id of ['site_107', 'site_1563', 'site_263', 'site_5342']) {
    assert.equal(values[id] ?? null, null);
  }
  assert.equal(map['7'].monitors, 37);
  assert.equal(map['6'].monitors, 29);
  for (const id of ['7', '6']) {
    const series = read('series/state-' + id + '/2026.json')['PM2.5'];
    assert.equal(series.n[series.t.indexOf(day)], map[id].monitors);
  }
});

test('Hisar and Karnataka charts and downloads use corrected membership on real dates', () => {
  const coverage = read('coverage.json'), stations = read('stations.json');
  const m = read('daily/PM2.5-2024.json');
  for (const day of ['2024-11-04', '2024-08-11']) {
    const values = Object.fromEntries(m.stations.map((sid,i) => [sid,m.v[m.t.indexOf(day)][i]]));
    const table = { [day]: Object.fromEntries(Object.entries(values).map(([sid,v]) => [sid, { 'PM2.5':v }])) };
    const rows = core.exportRows(table,coverage,stations,['PM2.5'],'city');
    const hisar = rows.find(r=>r[1]==='Hisar');
    if (day === '2024-11-04') assert.deepEqual(hisar, [day,'Hisar','Haryana',273,1]);
    else assert.equal(hisar, undefined);
    assert(rows.some(r=>r[1]==='Chamarajanagar' && r[2]==='Karnataka'));
    const states = core.aggregate(values,coverage,'state');
    for (const id of ['6','29']) {
      const s = read('series/state-'+id+'/2024.json')['PM2.5'];
      assert.equal(s.v[s.t.indexOf(day)], Math.round(states[id].v*10)/10);
      assert.equal(s.n[s.t.indexOf(day)], states[id].monitors);
    }
  }
});

test('missing pollutants have separate denominators; each city has equal weight; zero is retained', () => {
  const coverage = { states: { A: { name:'State A' } }, stationUnit: {
    one:{state:'A',city:'alpha'},two:{state:'A',city:'alpha'},three:{state:'A',city:'beta'} } };
  const stations = [{id:'one',city:'Alpha'},{id:'two',city:'Alpha'},{id:'three',city:'Beta'}];
  const table = { '2026-01-01':{one:{PM10:10,CO:0},two:{PM10:30},three:{PM10:60,CO:10}} };
  const rows = core.exportRows(table,coverage,stations,['PM10','CO','NH3'],'state');
  assert.deepEqual(rows[1],['2026-01-01','State A',40,3,2,5,2,2,'',0,0]);
  const cityRows = core.exportRows(table,coverage,stations,['CO'],'city');
  assert.deepEqual(cityRows[1],['2026-01-01','Alpha','State A',0,1]);
});
