(function () {
  'use strict';
  var data = JSON.parse(document.getElementById('boundaryData').textContent).editions;
  var get = function (id) { return document.getElementById('boundary' + id); };
  var level = get('Level'), region = get('Region'), version = get('Version'), format = get('Format');
  var current = null;
  function options(select, rows) {
    select.replaceChildren();
    rows.forEach(function (row) {
      var option = document.createElement('option');
      option.value = row[0]; option.textContent = row[1]; select.appendChild(option);
    });
  }
  function regions() {
    var names = Array.from(new Set(data.filter(function (e) { return e.level === level.value; }).map(function (e) { return e.region; })));
    names.sort(function (a, b) { return a === 'India' ? -1 : b === 'India' ? 1 : a.localeCompare(b); });
    options(region, names.map(function (name) { return [name, name]; }));
    versions();
  }
  function versions() {
    var rows = data.filter(function (e) { return e.level === level.value && e.region === region.value; });
    options(version, [['', 'Choose a version']].concat(rows.map(function (e) { return [e.id, e.label]; })));
    current = null; get('Selection').hidden = true;
  }
  function file() {
    if (!current) return;
    var selected = current.downloads[Number(format.value)];
    get('Download').href = selected.url;
    get('Size').textContent = (selected.bytes / 1048576).toFixed(1) + ' MB';
    get('Checksum').textContent = selected.sha256;
  }
  function select() {
    current = data.find(function (e) { return e.id === version.value; });
    get('Selection').hidden = !current;
    if (!current) return;
    get('Title').textContent = current.region + ' · ' + current.level + ' · ' + current.label;
    get('Vintage').textContent = current.vintage;
    get('Caution').textContent = current.caution;
    var v = current.validation;
    get('Counts').textContent = v.features.toLocaleString() + ' features · ' + v.unique_keys.toLocaleString() + ' unique constituency keys · ' + v.display_only_features + ' display-only areas · ' + v.invalid_geometries + ' invalid geometries. CRS: ' + v.crs + '.';
    get('Details').textContent = current.details;
    get('License').textContent = current.license;
    get('Source').href = current.source_url;
    options(format, current.downloads.map(function (f, i) { return [String(i), f.format]; }));
    file();
    history.replaceState(null, '', '#' + current.id);
  }
  function fromHash() {
    var entry = data.find(function (e) { return '#' + e.id === location.hash; });
    if (!entry) return;
    level.value = entry.level; regions(); region.value = entry.region; versions();
    version.value = entry.id; select();
  }
  level.addEventListener('change', regions);
  region.addEventListener('change', versions);
  version.addEventListener('change', select);
  format.addEventListener('change', file);
  window.addEventListener('hashchange', fromHash);
  regions(); fromHash();
  get('Picker').hidden = false;
  document.getElementById('allBoundaryDownloads').open = false;
}());
