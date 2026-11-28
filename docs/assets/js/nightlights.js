(function () {
  'use strict';
  const get = id => document.getElementById(id);
  const geography = get('nightlightsGeography');
  const product = get('nightlightsProduct');
  const format = get('nightlightsFormat');
  const labels = { ac: 'Assembly constituencies', pc: 'Parliamentary constituencies', district: 'Districts' };
  const editions = { ac: 'Fixed boundary: Susewind 2014 reference.', pc: 'Fixed boundary: DataMeet 2019, full geometry.', district: 'Fixed boundary: DataMeet Census 2011.' };
  const cautions = {
    ac: 'Incomplete AC coverage. Sangha has no territorial polygon and its values are blank.',
    pc: 'The 2019 reference map is held fixed for every data year.',
    district: 'Code 0 is an unassigned area, not a Census district.'
  };
  const terms = {
    ac: 'AC geometry: CC BY-NC-SA 4.0. Non-commercial and share-alike terms apply.',
    pc: 'PC geometry: CC BY-SA 2.5 India. Raster source terms also apply.',
    district: 'District geometry: CC BY 2.5 India. Raster source terms also apply.'
  };
  fetch('downloads.json').then(response => {
    if (!response.ok) throw new Error('Download index unavailable');
    return response.json();
  }).then(files => {
    function update() {
      const file = files.find(f => f.geography === geography.value && f.product === product.value && f.file.endsWith('.' + format.value));
      const link = get('nightlightsDownload');
      get('nightlightsTitle').textContent = labels[geography.value];
      get('nightlightsBoundary').textContent = editions[geography.value];
      get('nightlightsCaution').textContent = cautions[geography.value];
      get('nightlightsTerms').textContent = terms[geography.value];
      if (!file || !file.url || !/^[a-f0-9]{64}$/.test(file.sha256)) {
        link.removeAttribute('href');
        link.setAttribute('aria-disabled', 'true');
        link.textContent = 'File unavailable';
        get('nightlightsSize').textContent = '';
        get('nightlightsRows').textContent = '';
        get('nightlightsChecksum').textContent = '';
        return;
      }
      get('nightlightsTitle').textContent = labels[geography.value] + ' · ' + file.years.join('–');
      link.href = file.url;
      link.removeAttribute('aria-disabled');
      link.textContent = 'Download ' + format.value.toUpperCase();
      get('nightlightsSize').textContent = (file.bytes / 1e6).toFixed(1) + ' MB';
      get('nightlightsRows').textContent = file.rows.toLocaleString('en-IN') + ' rows · ' + file.file;
      get('nightlightsChecksum').textContent = file.sha256;
    }
    [geography, product, format].forEach(control => control.addEventListener('change', update));
    update();
    get('nightlightsPicker').hidden = false;
    get('nightlightsLoading').hidden = true;
  }).catch(() => {
    get('nightlightsLoading').textContent = 'The download index could not be loaded. Please reload this page.';
  });
}());
