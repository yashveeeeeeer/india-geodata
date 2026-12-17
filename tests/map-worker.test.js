const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const d3 = require('../docs/assets/vendor/d3-7.9.0.min.js');
const topojson = require('../docs/assets/vendor/topojson-3.0.2.min.js');

for (const level of ['districts', 'states']) {
  test(level + ' worker reproduces every region and both outlines', () => {
    const topo = require('../docs/maps/data/' + level + '.topo.json');
    const object = topo.objects[level];
    const features = topojson.feature(topo, object);
    const root = path.join(__dirname, '../docs/assets/js');
    let result;
    const scope = vm.createContext({
      self: {postMessage: value => { result = value; }},
      importScripts: (...urls) => {
        for (const url of urls) vm.runInContext(fs.readFileSync(path.join(root, url), 'utf8'), scope);
      }
    });
    vm.runInContext(fs.readFileSync(path.join(root, 'maps-worker.js'), 'utf8'), scope);
    for (const extent of [[[30, 30], [970, 970]], [[36, 36], [1164, 764]]]) {
      scope.self.onmessage({data: {topo, extent, level}});
      const projection = d3.geoMercator().fitExtent(extent, features);
      const draw = d3.geoPath(projection);
      assert.equal(result.scale, projection.scale());
      assert.deepEqual(Array.from(result.translate), projection.translate());
      assert.equal(result.paths.length, features.features.length);
      features.features.forEach((f, i) => assert.equal(result.paths[i], draw(f)));
      const states = level === 'states' ? (a, b) => a !== b :
        (a, b) => a !== b && a.properties.state_lgd !== b.properties.state_lgd;
      assert.equal(result.outlines.state, draw(topojson.mesh(topo, object, states)));
      assert.equal(result.outlines.outer, draw(topojson.mesh(topo, object, (a, b) => a === b)));
    }
  });
}
