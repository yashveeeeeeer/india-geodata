(() => {
  const dialog = document.getElementById('chai-dialog');
  if (!dialog.showModal) return;

  const app = document.getElementById('chai-app');
  const android = /Android/i.test(navigator.userAgent);
  const ios = /iPhone|iPad|iPod/i.test(navigator.userAgent) ||
    (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  if (ios) {
    app.href = app.getAttribute('href').replace('upi://', 'gpay://upi/');
    app.textContent = 'Open Google Pay';
  }
  app.hidden = !android && !ios;
  if (!app.hidden) {
    const scan = document.getElementById('chai-scan');
    scan.href = app.getAttribute('href');
    scan.setAttribute('aria-label', app.textContent);
    document.getElementById('chai-help').textContent = 'Tap the QR code to pay or the ID to copy it.';
  }

  for (const link of document.querySelectorAll('.chai-link')) {
    link.addEventListener('click', event => {
      // Keep the original tap for Android's app chooser. Leave the QR and ID
      // available even when the browser or payment app declines the handoff.
      if (!android) event.preventDefault();
      dialog.showModal();
    });
  }

  const copy = document.getElementById('chai-copy');
  const id = document.getElementById('chai-id');
  const status = document.getElementById('chai-status');
  let timer;
  function clearStatus() {
    clearTimeout(timer);
    status.textContent = '';
  }
  copy.addEventListener('click', async () => {
    clearStatus();
    try {
      await navigator.clipboard.writeText(id.textContent);
      if (!dialog.open) return;
      status.textContent = 'Copied';
      timer = setTimeout(clearStatus, 1800);
    } catch {
      if (!dialog.open) return;
      window.getSelection().selectAllChildren(id);
      status.textContent = 'ID selected. Copy it manually.';
    }
  });
  dialog.addEventListener('close', clearStatus);
})();
