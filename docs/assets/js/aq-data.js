(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.AirQualityData = factory();
}(typeof window === 'object' ? window : this, function () {
  'use strict';

  // Maps and downloads use the same station assignments and city weighting.
  function aggregate(values, coverage, level) {
    var groups = {}, result = {};
    Object.keys(values).forEach(function (sid) {
      var u = coverage && coverage.stationUnit && coverage.stationUnit[sid];
      var value = values[sid];
      if (!u || !u[level] || value == null || !Number.isFinite(value)) return;
      var city = u.city || sid, key = u[level] + '|' + city;
      var group = groups[key] || (groups[key] = { unit: u[level], sum: 0, n: 0 });
      group.sum += value; group.n++;
    });
    Object.keys(groups).forEach(function (key) {
      var g = groups[key], a = result[g.unit] || (result[g.unit] = { v: 0, cities: 0, monitors: 0 });
      a.v += g.sum / g.n; a.cities++; a.monitors += g.n;
    });
    Object.keys(result).forEach(function (key) { result[key].v /= result[key].cities; });
    return result;
  }

  function exportRows(table, coverage, stations, pollutants, level) {
    var byState = level === 'state';
    var header = byState ? ['date', 'state'] : ['date', 'city', 'state'];
    pollutants.forEach(function (p) {
      header.push(p, p + '_monitors');
      if (byState) header.push(p + '_cities');
    });
    var cityNames = {};
    stations.forEach(function (s) {
      var u = coverage.stationUnit[s.id];
      if (u && u.city) cityNames[u.city] = { name: s.city, state: u.state };
    });
    var rows = [header];
    Object.keys(table).sort().forEach(function (day) {
      var ids = new Set(), summaries = {};
      pollutants.forEach(function (p) {
        var values = {};
        Object.keys(table[day]).forEach(function (sid) { values[sid] = table[day][sid][p]; });
        summaries[p] = aggregate(values, coverage, level);
        Object.keys(summaries[p]).forEach(function (id) { ids.add(id); });
      });
      Array.from(ids).sort().forEach(function (id) {
        var city = cityNames[id], stateId = byState ? id : city && city.state;
        var state = coverage.states[stateId];
        var row = byState ? [day, state ? state.name : id] : [day, city ? city.name : id, state ? state.name : ''];
        pollutants.forEach(function (p) {
          var a = summaries[p][id];
          row.push(a ? Math.round(a.v * 100) / 100 : '', a ? a.monitors : 0);
          if (byState) row.push(a ? a.cities : 0);
        });
        rows.push(row);
      });
    });
    return rows;
  }
  return { aggregate: aggregate, exportRows: exportRows };
}));
