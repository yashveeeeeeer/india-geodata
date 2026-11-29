(function () {
  'use strict';
  const item = JSON.parse(document.getElementById('groupedData').textContent)[0];
  const get = id => document.getElementById('grouped' + id);
  const base = get('Downloads').dataset.baseurl;
  const fields = ['layer', 'region', 'edition', 'format'];
  const controls = fields.map(key => get(key[0].toUpperCase() + key.slice(1)));
  const order = ['Existing road network', 'Candidate roads', 'Proposed roads', 'Habitations', 'Facilities', 'Block boundaries'];
  function update(start = 0, requested = {}, write = true) {
    let rows = item.files;
    fields.forEach((field, index) => {
      const control = controls[index];
      if (index >= start) {
        const choices = Array.from(new Set(rows.map(f => f[field])));
        choices.sort((a,b) => field === 'layer' ? (order.includes(a) ? order.indexOf(a) : 20) - (order.includes(b) ? order.indexOf(b) : 20) || a.localeCompare(b) : a.localeCompare(b));
        control.replaceChildren();
        get(field[0].toUpperCase() + field.slice(1) + 'Label').hidden = choices.length < 2;
        choices.forEach(value => { const option = document.createElement('option'); option.value = value; option.textContent = value; control.appendChild(option); });
        if (choices.includes(requested[field])) control.value = requested[field];
      }
      rows = rows.filter(f => f[field] === control.value);
    });
    const file = rows[0];
    get('Title').textContent = file.layer + ' · ' + file.region + (file.edition === 'Source date unverified' ? '' : ' · ' + file.edition);
    get('Coverage').textContent = file.note;
    get('Terms').textContent = 'Terms: ' + item.license_id + '. Check source-specific terms before use.';
    get('Download').href = file.url.startsWith('/') ? base + file.url : file.url;
    get('Download').textContent = 'Download ' + (file.format === 'zip' ? 'ZIP' : file.format);
    get('Size').textContent = file.size || (file.bytes / 1048576).toFixed(1) + ' MB';
    get('Metadata').href = item.metadata_url;
    get('Originals').href = base + '/#' + item.name;
    if (write) history.replaceState(null, '', '#' + new URLSearchParams(Object.fromEntries(fields.map((field,i) => [field,controls[i].value]))).toString());
  }
  function restore() {
    const hash = location.hash.slice(1), state = new URLSearchParams(hash);
    update(0, Object.fromEntries(state), false);
  }
  controls.forEach((control,i) => control.addEventListener('change', () => update(i + 1)));
  window.addEventListener('hashchange', restore);
  restore(); get('Picker').hidden = false;
}());
