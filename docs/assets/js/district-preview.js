(function () {
  'use strict';
  var panel = document.getElementById('district-preview');
  if (!panel) return;
  var message = panel.querySelector('output');
  var choice = panel.querySelector('select');
  var map = panel.querySelector('svg');
  var selected;
  var loading = false;
  panel.hidden = false;
  panel.addEventListener('toggle', async function () {
    if (!panel.open || loading) return;
    loading = true;
    message.textContent = 'Loading the district preview…';
    try {
      var response = await fetch(panel.dataset.url);
      if (!response.ok) throw new Error('Preview unavailable');
      var districts = await response.json();
      var paths = new Map();
      var options = document.createDocumentFragment();
      var shapes = document.createDocumentFragment();
      Object.keys(districts).sort(function (a, b) {
        return districts[a][0].localeCompare(districts[b][0], 'en');
      }).forEach(function (code) {
        var row = districts[code];
        var path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('d', row[2]);
        path.dataset.code = code;
        paths.set(code, path);
        shapes.appendChild(path);
        if (code !== '0') options.appendChild(new Option(row[0] + ' · ' + row[1] + ' (' + code + ')', code));
      });
      function select(code) {
        if (!paths.has(code) || code === '0') return;
        if (selected) selected.classList.remove('selected');
        selected = paths.get(code);
        selected.classList.add('selected');
        choice.value = code;
        var row = districts[code];
        message.textContent = row[0] + ', ' + row[1] + ' · Census code ' + code +
          (row[2] ? '' : ' · Too small at this scale');
      }
      choice.replaceChildren(options);
      map.replaceChildren(shapes);
      choice.addEventListener('change', function () { select(choice.value); });
      map.addEventListener('click', function (e) { select(e.target.dataset.code); });
      select('617');
      panel.querySelector('.district-controls').hidden = false;
    } catch (error) {
      message.textContent = 'Preview unavailable. Close and reopen to retry. The ZIP files are available below.';
      loading = false;
    }
  });
}());
