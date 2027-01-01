// Use the same PDF settings and integrity pin in both execution contexts.
(function () {
  'use strict';
  var JSPDF_URL = 'https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js';
  var JSPDF_SRI = 'sha384-JcnsjUPPylna1s1fvi1u12X5qjY5OL56iySh75FdtrwhO/SWXgMjoVqcKyIIWOLk';

  async function encode(image, width, height) {
    var doc = new self.jspdf.jsPDF({
      orientation: width >= height ? 'landscape' : 'portrait', unit: 'px',
      format: [width, height], hotfixes: ['px_scaling'], compress: true
    });
    var png = new Uint8Array(await image.arrayBuffer());
    doc.addImage(png, 'PNG', 0, 0, width, height, undefined, 'FAST');
    return doc.output('blob');
  }

  if (typeof document === 'undefined') {
    self.onmessage = async function (event) {
      try {
        // importScripts has no integrity option. Verify bytes before execution.
        if (!('integrity' in Request.prototype)) throw new Error('Integrity unavailable');
        var response = await fetch(JSPDF_URL, { integrity: JSPDF_SRI, credentials: 'omit' });
        if (!response.ok) throw new Error('PDF library unavailable');
        var url = URL.createObjectURL(await response.blob());
        try { importScripts(url); } finally { URL.revokeObjectURL(url); }
        var data = event.data;
        self.postMessage(await encode(data.image, data.width, data.height));
      } catch (err) { self.postMessage(null); }
    };
    return;
  }

  var workerUrl = document.currentScript.src;
  function background(image, width, height) {
    return new Promise(function (resolve) {
      var worker;
      var timer = setTimeout(function () { finish(null); }, 45000);
      function finish(result) {
        clearTimeout(timer);
        if (worker) worker.terminate();
        resolve(result);
      }
      try {
        worker = new Worker(workerUrl);
        worker.onmessage = function (e) { finish(e.data); };
        worker.onerror = worker.onmessageerror = function () { finish(null); };
        worker.postMessage({ image: image, width: width, height: height });
      } catch (err) { finish(null); }
    });
  }

  window.makeMapPdf = async function (image, width, height, loadScript) {
    if (window.Worker) {
      var result = await background(image, width, height);
      if (result) return result;
    }
    if (!window.jspdf) await loadScript(JSPDF_URL, JSPDF_SRI);
    return encode(image, width, height);
  };
})();
