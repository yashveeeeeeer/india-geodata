(function () {
  'use strict';
  const data = JSON.parse(document.getElementById('transitData').textContent);
  const network = document.getElementById('transitNetwork');
  const file = document.getElementById('transitFile');
  const download = document.getElementById('transitDownload');
  function selectedNetwork() { return data.networks.find(item => item.id === network.value); }
  function showFile() {
    const item = selectedNetwork().files.find(item => item.filename === file.value);
    download.href = item.url;
    download.textContent = 'Download ' + item.label;
    document.getElementById('transitDetails').textContent = item.size + ' · SHA-256: ' + item.sha256;
  }
  function showNetwork() {
    const item = selectedNetwork();
    file.replaceChildren();
    item.files.forEach(item => {
      const option = document.createElement('option');
      option.value = item.filename;
      option.textContent = item.label;
      file.appendChild(option);
    });
    document.getElementById('transitCoverage').textContent = item.note;
    showFile();
  }
  network.addEventListener('change', showNetwork);
  file.addEventListener('change', showFile);
  showNetwork();
  document.getElementById('transitPicker').hidden = false;
}());
