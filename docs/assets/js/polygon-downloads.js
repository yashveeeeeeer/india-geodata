(function () {
  'use strict';
  var data = JSON.parse(document.getElementById('polygonData').textContent).editions;
  var get = function (id) { return document.getElementById('polygon' + id); };
  var collection = get('Collection'), theme = get('Theme'), version = get('Version'), format = get('Format');
  var current = null;
  function options(select, rows) {
    select.replaceChildren();
    rows.forEach(function (row) {
      var option = document.createElement('option');
      option.value = row[0]; option.textContent = row[1]; select.appendChild(option);
    });
  }
  function file() {
    if (!current) return;
    var selected = current.downloads[Number(format.value)];
    get('Download').href = selected.url;
    get('Size').textContent = (selected.bytes / 1048576).toFixed(1) + ' MB';
  }
  function select() {
    current = data.find(function (e) { return e.id === version.value && e.collection === collection.value && e.theme === theme.value; });
    get('Selection').hidden = !current;
    if (!current) { get('Download').removeAttribute('href'); return; }
    if (get('Heading')) get('Heading').textContent = collection.value === 'env-landuse' ? 'Land use and parks' : 'Healthcare facilities';
    get('Title').textContent = current.title;
    get('Coverage').textContent = current.coverage_note;
    get('Credit').textContent = current.credit;
    get('Source').href = current.source_url;
    get('License').href = current.license_url;
    options(format, current.downloads.map(function (f, i) { return [String(i), f.format]; }));
    file();
    history.replaceState(null, '', '#' + current.id);
  }
  function versions() {
    var rows = data.filter(function (e) { return e.collection === collection.value && e.theme === theme.value; });
    rows.sort(function (a, b) { return (b.snapshot_date || '').localeCompare(a.snapshot_date || ''); });
    options(version, rows.map(function (e, i) { return [e.id, e.version + (i === 0 && e.snapshot_date ? ' (latest available)' : '')]; }));
    select();
  }
  function themes() {
    var rows = data.filter(function (e) { return e.collection === collection.value; });
    var names = Array.from(new Set(rows.map(function (e) { return e.theme; })));
    var order = ['landuse', 'parks', 'hyderabad', 'healthcare', 'nic-points'];
    names.sort(function (a, b) { return order.indexOf(a) - order.indexOf(b); });
    options(theme, names.map(function (name) { return [name, rows.find(function (e) { return e.theme === name; }).title]; }));
    versions();
  }
  function fromHash() {
    var requested = location.hash.slice(1);
    var entry = data.find(function (e) { return e.id === requested; });
    if (entry) {
      collection.value = entry.collection; themes(); theme.value = entry.theme; versions();
      version.value = entry.id; select();
    } else {
      if (requested === 'env-landuse' || requested === 'healthcare-facilities') collection.value = requested;
      themes();
    }
  }
  collection.addEventListener('change', themes);
  theme.addEventListener('change', versions);
  version.addEventListener('change', select);
  format.addEventListener('change', file);
  window.addEventListener('hashchange', fromHash);
  fromHash();
  get('Picker').hidden = false;
}());
