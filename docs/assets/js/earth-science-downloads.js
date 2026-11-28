(function () {
  'use strict';
  var data = JSON.parse(document.getElementById('earthData').textContent).editions;
  var get = function (id) { return document.getElementById('earth' + id); };
  var collection = get('Collection'), version = get('Version'), format = get('Format');
  var current = null;
  function options(select, rows) {
    select.replaceChildren();
    rows.forEach(function (row) {
      var option = document.createElement('option');
      option.value = row[0]; option.textContent = row[1]; select.appendChild(option);
    });
  }
  function download() {
    if (!current) return;
    var file = current.downloads[Number(format.value)];
    get('Download').href = file.url;
    get('Size').textContent = (file.bytes / 1048576).toFixed(1) + ' MB';
  }
  function select() {
    current = data.find(function (e) { return e.id === version.value && e.collection === collection.value; });
    get('Selection').hidden = !current;
    if (!current) { get('Download').removeAttribute('href'); return; }
    get('Title').textContent = current.title;
    get('Coverage').textContent = current.coverage_note;
    get('Credit').textContent = current.credit;
    get('Source').href = current.source_url;
    get('License').href = current.license_url;
    options(format, current.downloads.map(function (f, i) { return [String(i), f.format]; }));
    download();
    history.replaceState(null, '', '#' + current.id);
  }
  function versions(requested) {
    var rows = data.filter(function (e) { return e.collection === collection.value; });
    rows.sort(function (a, b) { return b.snapshot_date.localeCompare(a.snapshot_date); });
    options(version, rows.map(function (e, i) { return [e.id, e.version + (i === 0 ? ' (latest available)' : '')]; }));
    if (rows.some(function (e) { return e.id === requested; })) version.value = requested;
    select();
  }
  function fromHash() {
    var requested = location.hash.slice(1);
    var entry = data.find(function (e) { return e.id === requested; });
    if (entry) collection.value = entry.collection;
    else if (data.some(function (e) { return e.collection === requested; })) collection.value = requested;
    versions(entry ? entry.id : null);
  }
  collection.addEventListener('change', function () { versions(); });
  version.addEventListener('change', select);
  format.addEventListener('change', download);
  window.addEventListener('hashchange', fromHash);
  fromHash();
  get('Picker').hidden = false;
}());
