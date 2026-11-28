(function () {
  'use strict';
  const dataNode = document.getElementById('resultsData');
  if (!dataNode) return;
  let collections;
  try { collections = JSON.parse(dataNode.textContent).collections; } catch (_) { return; }
  if (!Array.isArray(collections) || !collections.length) return;
  const isCsv = file => file.format === 'csv' || file.format === 'csv.gz';
  const downloadOrder = file => isCsv(file) ? 0 : file.download_kind === 'GIS data' ? 1 : 2;
  collections.forEach(collection => collection.files.sort((a, b) => downloadOrder(a) - downloadOrder(b)));
  const el = name => document.getElementById('results' + name);
  const controls = ['Kind', 'Election', 'Region', 'Edition'];
  const fields = ['download_kind', 'election_type', 'region', 'edition'];
  const formats = { zip: 'GIS package (.zip)', 'csv.gz': 'CSV (.gz)', csv: 'CSV', parquet: 'Parquet', geoparquet: 'GeoParquet', dta: 'Stata', pdf: 'PDF' };
  const option = (value, label) => { const node = document.createElement('option'); node.value = value; node.textContent = label; return node; };
  function options(node, values, selected) {
    node.replaceChildren();
    values.forEach(([value, label]) => node.appendChild(option(value, label)));
    if (values.some(([value]) => value === selected)) node.value = selected;
  }
  const current = () => collections.find(c => c.name === el('Collection').value);
  function link(url, label) { const a = document.createElement('a'); a.href = url; a.textContent = label; return a; }
  function showFile() {
    const collection = current();
    const file = collection && collection.files.find(f => f.id === el('File').value);
    el('Selection').hidden = !file;
    if (!file) return;
    el('Title').textContent = collection.title;
    el('Description').textContent = file.description;
    el('Coverage').textContent = [file.election_type, file.region, file.edition].join(' · ');
    el('Download').href = file.download_url;
    el('Download').textContent = 'Download ' + (formats[file.format] || file.format);
    el('Size').textContent = file.size;
    el('Note').textContent = (file.coverage_note || '').split('.')[0];
    el('Credit').replaceChildren(link(collection.sources[0].url, collection.credit_short));
    el('Metadata').href = collection.metadata_url;
    el('License').href = file.terms_url || collection.license.url;
    history.replaceState(null, '', '#' + file.id);
  }
  function populate(start = 0, requestedFile) {
    const collection = current();
    if (!collection) {
      el('Selection').hidden = true;
      controls.forEach(name => { el(name + 'Label').hidden = true; });
      return;
    }
    let files = collection.files;
    controls.forEach((name, index) => {
      if (index >= start) {
        const values = [...new Set(files.map(f => f[fields[index]]))];
        options(el(name), values.map(value => {
          let label = value;
          if (name === 'Kind') {
            const group = files.filter(file => file.download_kind === value);
            if (value === 'GIS data') label = collection.collection_id === 'sage' ? 'GIS points' : 'GIS boundaries';
            else if (value === 'Original data' && group.every(isCsv)) label = 'Source CSV';
            else if (value === 'Derived tables' && group.every(isCsv)) label = 'CSV winners';
          }
          return [value, label];
        }), requestedFile && requestedFile[fields[index]]);
        el(name + 'Label').hidden = values.length < 2;
      }
      files = files.filter(f => f[fields[index]] === el(name).value);
    });
    options(el('File'), files.map(f => [f.id, f.label + ' -- ' + (formats[f.format] || f.format)]), requestedFile && requestedFile.id);
    el('FileLabel').hidden = files.length < 2;
    showFile();
  }
  function fromHash() {
    const hash = location.hash.slice(1);
    const collection = collections.find(c => c.name === hash || c.files.some(f => f.id === hash));
    if (!collection) {
      el('Collection').value = '';
      populate();
      return;
    }
    el('Collection').value = collection.name;
    populate(0, collection.files.find(f => f.id === hash));
  }
  collections.forEach(c => el('Collection').appendChild(option(c.name, c.title)));
  el('Collection').addEventListener('change', () => {
    if (!current()) history.replaceState(null, '', location.pathname + location.search);
    populate();
  });
  controls.forEach((name, i) => el(name).addEventListener('change', () => populate(i + 1)));
  el('File').addEventListener('change', showFile);
  window.addEventListener('hashchange', fromHash);
  el('Picker').hidden = false;
  fromHash();
}());
