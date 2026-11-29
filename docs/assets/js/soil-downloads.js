(function () {
  'use strict';
  const data = JSON.parse(document.getElementById('soilData').textContent);
  const depth = document.getElementById('soilDepth');
  const download = document.getElementById('soilDownload');
  const details = document.getElementById('soilDetails');
  function selectDepth() {
    const file = data.files.find(item => item.depth === depth.value);
    download.hidden = !file;
    if (!file) {
      download.removeAttribute('href');
      details.textContent = '';
      return;
    }
    download.href = file.url;
    download.textContent = 'Download ' + file.label + ' GeoTIFF';
    details.textContent = file.size + ' · Four bands: mean, median, q05, q95';
  }
  depth.addEventListener('change', selectDepth);
  selectDepth();
  document.getElementById('soilPicker').hidden = false;
}());
