(function (root) {
  'use strict';
  function checkDate(registry, value) {
    const date = new Date(value + 'T00:00:00Z');
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value) || !Number.isFinite(date.getTime()) || date.toISOString().slice(0, 10) !== value) {
      return { valid: false, message: 'Enter a valid date.' };
    }
    const events = registry.events.filter(event => event.effective_date <= value);
    const next = registry.events.find(event => event.effective_date > value) || null;
    let nameNote = '';
    if (value >= '1991-01-01' && value < '2000-11-09') nameNote = 'Uttaranchal had not yet been created from Uttar Pradesh.';
    else if (value >= '2000-11-09' && value < '2007-01-01') nameNote = 'Uttaranchal was a separate state. Its later name, Uttarakhand, took effect on 1 January 2007.';
    else if (value >= '2007-01-01') nameNote = 'The name Uttarakhand applies from 1 January 2007; the renaming alone is not a boundary change.';
    return { valid: true, exactGeometryAvailable: false, snapshotYear: null,
      lastEvent: events.length ? events[events.length - 1] : null, nextEvent: next, nameNote,
      message: 'No verified exact-date geometry is available for ' + value + '. Choose a census snapshot separately; it will not be relabelled as this date.' };
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { checkDate };
  if (!root.document) return;
  const document = root.document;
  const data = document.getElementById('historical-state-registry');
  if (!data) return;
  const registry = JSON.parse(data.textContent);
  const year = document.getElementById('history-year');
  const edition = document.getElementById('history-edition');
  const panel = document.getElementById('history-snapshot');
  function paragraph(parent, text) {
    const element = document.createElement('p'); element.textContent = text; parent.appendChild(element);
  }
  function updateEditions() {
    const snapshot = registry.snapshots.find(item => String(item.year) === year.value);
    edition.replaceChildren();
    if (snapshot.state_gis) {
      const option = document.createElement('option'); option.value = 'states';
      option.textContent = 'State polygons (approximated)'; edition.appendChild(option);
    }
    const option = document.createElement('option'); option.value = 'original';
    option.textContent = 'Original district snapshot'; edition.appendChild(option);
    showSnapshot();
  }
  function showSnapshot() {
    const snapshot = registry.snapshots.find(item => String(item.year) === year.value);
    panel.replaceChildren();
    if (edition.value === 'states' && snapshot.state_gis) {
      paragraph(panel, snapshot.state_gis.summary);
      const links = document.createElement('div'); links.className = 'history-links';
      Object.entries(snapshot.state_gis.downloads).forEach(([format, url]) => {
        const link = document.createElement('a'); link.href = url;
        link.textContent = 'Download ' + format; links.appendChild(link);
      });
      panel.appendChild(links);
      paragraph(panel, snapshot.state_gis.notes);
      return;
    }
    paragraph(panel, snapshot.year + ': ' + snapshot.rows + ' source rows, ' + snapshot.named_groups + ' named groups, ' + snapshot.null_group_rows + ' unassigned rows.');
    paragraph(panel, snapshot.notes);
    const links = document.createElement('div'); links.className = 'history-links';
    Object.entries(snapshot.downloads).forEach(([format, url]) => {
      const link = document.createElement('a'); link.href = url; link.textContent = 'Download ' + format; links.appendChild(link);
    });
    panel.appendChild(links);
  }
  function showDate(event) {
    if (event) event.preventDefault();
    const result = checkDate(registry, document.getElementById('history-date').value);
    const output = document.getElementById('history-date-result'); output.replaceChildren();
    paragraph(output, result.message);
    if (!result.valid) return;
    if (result.nameNote) paragraph(output, result.nameNote);
    if (result.lastEvent) paragraph(output, 'Latest listed event on or before this date: ' + result.lastEvent.effective_date + ', ' + result.lastEvent.title + '. Other changes may be absent.');
    else paragraph(output, 'This registry has no listed event on or before this date.');
  }
  year.addEventListener('change', updateEditions);
  edition.addEventListener('change', showSnapshot);
  document.getElementById('history-date-form').addEventListener('submit', showDate);
  updateEditions(); showDate();
})(typeof window !== 'undefined' ? window : globalThis);
