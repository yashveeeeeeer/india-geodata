// Only the initial unfiltered district view. The editor also works without a worker.
'use strict';
importScripts('../vendor/d3-7.9.0.min.js', '../vendor/topojson-3.0.2.min.js');

self.onmessage = function (event) {
  var data = event.data;
  var topo = data.topo;
  var object = topo.objects.districts;
  var fc = topojson.feature(topo, object);
  var projection = d3.geoMercator().fitExtent(data.extent, fc);
  var path = d3.geoPath(projection);
  self.postMessage({
    scale: projection.scale(),
    translate: projection.translate(),
    paths: fc.features.map(function (feature) { return path(feature); }),
    outlines: {
      state: path(topojson.mesh(topo, object, function (a, b) {
        return a !== b && a.properties.state_lgd !== b.properties.state_lgd;
      })),
      outer: path(topojson.mesh(topo, object, function (a, b) { return a === b; }))
    }
  });
};
