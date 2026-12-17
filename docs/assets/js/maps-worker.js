// The client and its worker share a versioned URL. Both maps have a
// synchronous fallback for restricted browsers and failed worker loads.
'use strict';
if (typeof document !== 'undefined') {
  window.projectBoundaries = (function (url) {
    return function (topo, level, extent) {
      if (!window.Worker) return Promise.resolve(null);
      return new Promise(function (resolve) {
        var worker;
        var timer = setTimeout(function () { finish(null); }, 5000);
        function finish(result) {
          clearTimeout(timer);
          if (worker) worker.terminate();
          resolve(result);
        }
        try {
          worker = new Worker(url);
          worker.onmessage = function (e) { finish(e.data); };
          worker.onerror = worker.onmessageerror = function () { finish(null); };
          worker.postMessage({ topo: topo, level: level, extent: extent });
        } catch (err) { finish(null); }
      });
    };
  })(document.currentScript.src);
} else {
  importScripts('../vendor/d3-7.9.0.min.js', '../vendor/topojson-3.0.2.min.js');

  self.onmessage = function (event) {
    var data = event.data;
    var topo = data.topo;
    var object = topo.objects[data.level];
    var fc = topojson.feature(topo, object);
    var projection = d3.geoMercator().fitExtent(data.extent, fc);
    var path = d3.geoPath(projection);
    self.postMessage({
      scale: projection.scale(),
      translate: projection.translate(),
      paths: fc.features.map(function (feature) { return path(feature); }),
      outlines: {
        state: path(topojson.mesh(topo, object, function (a, b) {
          return a !== b && (data.level === 'states' || a.properties.state_lgd !== b.properties.state_lgd);
        })),
        outer: path(topojson.mesh(topo, object, function (a, b) { return a === b; }))
      }
    });
  };
}
