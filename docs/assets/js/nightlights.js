(function () {
  'use strict';
  const get = id => document.getElementById(id);
  const geography = get('nightlightsGeography');
  const edition = get('nightlightsEdition');
  const product = get('nightlightsProduct');
  const format = get('nightlightsFormat');
  const levels = { ac: 'AC', pc: 'PC', district: 'District' };
  const defaults = { ac: 'susewind-ac', pc: 'datameet-pc', district: 'district-census2011' };
  const label = boundary => (boundary.region && boundary.region !== 'India' ? boundary.region + ' · ' : '') + boundary.label;
  async function read(url) {
    const response = await fetch(url, { cache: 'no-cache' });
    if (!response.ok) throw new Error('Download index unavailable');
    return response.json();
  }
  Promise.all([read('downloads.json'), read('boundary-editions.json')]).then(([files, registry]) => {
    function update(writeHash = true) {
      get('earlier-district-harmonized').hidden = geography.value !== 'district' || product.value !== 'harmonized';
      const boundary = registry.editions.find(e => e.id === edition.value);
      if (!boundary) return;
      if (writeHash) {
        const state = new URLSearchParams({ geography: geography.value, edition: edition.value, product: product.value, format: format.value });
        history.replaceState(null, '', '#' + state.toString());
      }
      const file = files.find(f => f.boundary_edition === edition.value && f.product === product.value && f.file.endsWith('.' + format.value));
      const link = get('nightlightsDownload');
      get('nightlightsTitle').textContent = label(boundary);
      get('nightlightsBoundary').textContent = boundary.vintage;
      get('nightlightsCaution').textContent = boundary.available ? boundary.caution : boundary.reason;
      get('nightlightsTerms').textContent = 'Boundary terms: ' + boundary.license + '. Raster source terms also apply.';
      if (!boundary.available || !file || !file.url || !/^[a-f0-9]{64}$/.test(file.sha256)) {
        link.removeAttribute('href');
        link.setAttribute('aria-disabled', 'true');
        link.textContent = 'File unavailable';
        get('nightlightsSize').textContent = '';
        get('nightlightsRows').textContent = '';
        get('nightlightsChecksum').textContent = '';
        return;
      }
      const period = file.partial_year ? file.period_start + ' to ' + file.period_end + ' · partial-year' : file.years.join('–');
      get('nightlightsTitle').textContent = label(boundary) + ' · ' + period;
      link.href = file.url;
      link.removeAttribute('aria-disabled');
      link.textContent = 'Download ' + format.value.toUpperCase();
      get('nightlightsSize').textContent = file.bytes >= 1e6
        ? (file.bytes / 1e6).toFixed(1) + ' MB' : (file.bytes / 1e3).toFixed(1) + ' KB';
      get('nightlightsRows').textContent = file.rows.toLocaleString('en-IN') + ' rows · ' + file.file;
      get('nightlightsChecksum').textContent = file.sha256;
    }
    function changeGeography(writeHash = true) {
      edition.replaceChildren();
      registry.editions.filter(e => e.level === levels[geography.value]).forEach(boundary => {
        const option = document.createElement('option');
        option.value = boundary.id;
        option.textContent = label(boundary) + (boundary.available ? '' : ' (unavailable)');
        edition.appendChild(option);
      });
      edition.value = defaults[geography.value];
      update(writeHash);
    }
    function restore() {
      const hash = location.hash.slice(1);
      const state = new URLSearchParams(hash);
      const requested = state.get('geography') || (hash === 'earlier-district-harmonized' ? 'district' : hash);
      geography.value = Object.hasOwn(levels, requested) ? requested : 'ac';
      changeGeography(false);
      const boundary = registry.editions.find(e => e.id === state.get('edition') && e.level === levels[geography.value]);
      if (boundary) edition.value = boundary.id;
      const requestedProduct = state.get('product');
      product.value = ['harmonized', 'dmsp', 'viirs', 'viirs-monthly-2026', 'viirs-partial-2026'].includes(requestedProduct) ? requestedProduct : 'harmonized';
      format.value = state.get('format') === 'parquet' ? 'parquet' : 'csv';
      update(false);
    }
    geography.addEventListener('change', () => changeGeography());
    [edition, product, format].forEach(control => control.addEventListener('change', () => update()));
    window.addEventListener('hashchange', restore);
    restore();
    get('nightlightsPicker').hidden = false;
    get('nightlightsLoading').hidden = true;
  }).catch(() => {
    get('nightlightsLoading').textContent = 'The download index could not be loaded. Please reload this page.';
  });
}());
