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
    document.getElementById('chai-help').textContent = 'Choose an amount in your UPI app.';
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
  copy.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(id.textContent);
      copy.textContent = 'Copied';
    } catch {
      window.getSelection().selectAllChildren(id);
      copy.textContent = 'Copy manually';
    }
  });
  dialog.addEventListener('close', () => { copy.textContent = 'Copy UPI ID'; });
})();
