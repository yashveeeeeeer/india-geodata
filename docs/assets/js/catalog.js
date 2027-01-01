(function () {
  'use strict';

  var categorySelect = document.getElementById('categorySelect');
  var cards = document.querySelectorAll('.dataset-card');
  var reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

  // =========================================================================
  //  Resumable Download Manager
  //  Uses fetch + ReadableStream to download large files with progress.
  //  Falls back to normal <a> click for small files or unsupported browsers.
  // =========================================================================
  var CHUNK_THRESHOLD = 50 * 1024 * 1024; // 50 MB -- use resumable for files above this
  var activeDownloads = new Map();

  function parseSize(sizeStr) {
    if (!sizeStr) return 0;
    var m = sizeStr.match(/([\d.]+)\s*(GB|MB|KB|B)/i);
    if (!m) return 0;
    var n = parseFloat(m[1]);
    var u = m[2].toUpperCase();
    if (u === 'GB') return n * 1073741824;
    if (u === 'MB') return n * 1048576;
    if (u === 'KB') return n * 1024;
    return n;
  }

  function formatBytes(bytes) {
    if (bytes >= 1073741824) return (bytes / 1073741824).toFixed(1) + ' GB';
    if (bytes >= 1048576) return (bytes / 1048576).toFixed(1) + ' MB';
    if (bytes >= 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return bytes + ' B';
  }

  function createProgressUI(row, fileName) {
    var cell = row.querySelector('td:last-child');
    if (!cell) return null;
    cell.innerHTML = '';
    var wrap = document.createElement('div');
    wrap.className = 'dl-progress-wrap';
    wrap.innerHTML =
      '<div class="dl-progress-bar"><div class="dl-progress-fill" style="width:0%"></div></div>' +
      '<span class="dl-progress-text">0%</span>' +
      '<button class="dl-cancel-btn" title="Cancel">✕</button>';
    cell.appendChild(wrap);
    return {
      fill: wrap.querySelector('.dl-progress-fill'),
      text: wrap.querySelector('.dl-progress-text'),
      cancel: wrap.querySelector('.dl-cancel-btn'),
      cell: cell,
      restore: function() {
        cell.innerHTML = '<a href="' + row.dataset.dlUrl + '" class="btn-file-dl">Download</a>';
      }
    };
  }

  function resumableDownload(url, fileName, expectedSize, row) {
    if (activeDownloads.has(fileName)) return;
    var abortCtrl = new AbortController();
    activeDownloads.set(fileName, abortCtrl);
    var ui = createProgressUI(row, fileName);
    if (!ui) { window.open(url, '_blank'); return; }

    ui.cancel.addEventListener('click', function() {
      abortCtrl.abort();
      activeDownloads.delete(fileName);
      ui.text.textContent = 'Cancelled';
      setTimeout(function() { ui.restore(); }, 1500);
    });

    var received = 0;
    var chunks = [];

    fetch(url, { signal: abortCtrl.signal })
      .then(function(resp) {
        if (!resp.ok) throw new Error('HTTP ' + resp.status);
        var total = parseInt(resp.headers.get('content-length'), 10) || expectedSize;
        var reader = resp.body.getReader();

        function pump() {
          return reader.read().then(function(result) {
            if (result.done) return;
            chunks.push(result.value);
            received += result.value.length;
            var pct = total ? Math.min(100, Math.round(received / total * 100)) : 0;
            ui.fill.style.width = pct + '%';
            ui.text.textContent = formatBytes(received) + ' / ' + formatBytes(total) + '  (' + pct + '%)';
            return pump();
          });
        }
        return pump();
      })
      .then(function() {
        var blob = new Blob(chunks);
        var a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = fileName;
        document.body.appendChild(a);
        a.click();
        setTimeout(function() {
          URL.revokeObjectURL(a.href);
          document.body.removeChild(a);
        }, 100);
        ui.fill.style.width = '100%';
        ui.fill.style.background = '#22c55e';
        ui.text.textContent = 'Complete!';
        ui.cancel.style.display = 'none';
        activeDownloads.delete(fileName);
        setTimeout(function() { ui.restore(); }, 3000);
      })
      .catch(function(err) {
        activeDownloads.delete(fileName);
        if (err.name === 'AbortError') return;
        ui.fill.style.background = '#ef4444';
        ui.text.textContent = 'Failed -- click to retry';
        ui.cancel.style.display = 'none';
        ui.cell.style.cursor = 'pointer';
        ui.cell.onclick = function() {
          ui.cell.onclick = null;
          ui.cell.style.cursor = '';
          resumableDownload(url, fileName, expectedSize, row);
        };
      });
  }

  function blobDownload(url, fileName, row) {
    fetch(url)
      .then(function(resp) {
        if (!resp.ok) throw new Error('HTTP ' + resp.status);
        return resp.blob();
      })
      .then(function(blob) {
        var a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = fileName;
        document.body.appendChild(a);
        a.click();
        setTimeout(function() { URL.revokeObjectURL(a.href); a.remove(); }, 100);
      })
      .catch(function() {
        window.location.href = url;
      });
  }

  document.addEventListener('click', function(e) {
    var link = e.target.closest('.btn-file-dl');
    if (!link) return;
    var row = link.closest('tr');
    if (!row) return;
    var url = link.getAttribute('href');
    if (!url) return;
    var nameCell = row.querySelector('td:first-child');
    var fileName = nameCell ? nameCell.textContent.trim().split('/').pop() : '';
    var sizeCell = row.querySelectorAll('td')[2];
    var sizeStr = sizeCell ? sizeCell.textContent.trim() : '';
    var expectedSize = parseSize(sizeStr);
    var isRelease = url.indexOf('/releases/download/') !== -1;

    if (isRelease) {
      return;
    }

    e.preventDefault();
    row.dataset.dlUrl = url;

    if (expectedSize > CHUNK_THRESHOLD && window.ReadableStream) {
      resumableDownload(url, fileName, expectedSize, row);
    } else {
      blobDownload(url, fileName, row);
    }
  });

  // Older releases keep the original file name beside a cleaned- copy.
  function initDownloads(card) {
    var wrap = card.querySelector('.file-table-wrap');
    if (!wrap) return;
    var rows = Array.from(wrap.querySelectorAll('tbody tr'));
    var names = rows.map(function (row) { return row.cells[0].textContent.trim(); });
    var files = new Set(names);
    var versions = names.map(function (name) {
      if (name.startsWith('cleaned-')) return 'cleaned';
      if (name.startsWith('raw-') || files.has('cleaned-' + name)) return 'raw';
      return 'other';
    });
    if (!versions.includes('raw') || !versions.includes('cleaned')) return;

    var chooser = document.createElement('fieldset');
    chooser.className = 'file-versions';
    var legend = document.createElement('legend');
    legend.className = 'sr-only';
    legend.textContent = 'File version for ' + card.querySelector('.dataset-title').textContent;
    chooser.appendChild(legend);
    ['All files', 'Cleaned', 'Raw'].forEach(function (name, index) {
      var label = document.createElement('label');
      var input = document.createElement('input');
      input.type = 'radio';
      input.name = 'version-' + card.id;
      input.value = index === 0 ? 'all' : name.toLowerCase();
      input.checked = index === 0;
      input.addEventListener('change', function () {
        rows.forEach(function (row, i) {
          row.hidden = input.value !== 'all' && versions[i] !== input.value;
        });
        wrap.scrollTop = 0;
      });
      label.append(input, name);
      chooser.appendChild(label);
    });
    wrap.before(chooser);
  }

  // --- Category navigation ---
  document.querySelectorAll('.category-group').forEach(function (group) {
    var heading = group.querySelector('.category-heading');
    var content = group.querySelector('.category-content');
    content.inert = !group.open;
    heading.addEventListener('click', function () {
      group.classList.remove('category-jump');
      // Closed content must leave the tab order while its animation finishes.
      content.inert = group.open;
    });
    group.addEventListener('toggle', function () {
      content.inert = !group.open;
      if (!group.open && categorySelect && categorySelect.value === group.id) categorySelect.value = '';
    });
  });

  function revealCategory(group) {
    // A jump reveals the whole section before measuring the scroll destination.
    // Ordinary summary clicks use the native details transition.
    group.classList.add('category-jump');
    group.open = true;
    group.querySelector('.category-content').inert = false;
    if (categorySelect) categorySelect.value = group.id;
  }

  function jumpToCategory(category) {
    clearSearch();
    var group = document.getElementById(category);
    if (!group || !group.classList.contains('category-group')) return;
    revealCategory(group);
    var heading = group.querySelector('.category-heading');
    heading.focus({ preventScroll: true });
    group.scrollIntoView({ behavior: reducedMotion.matches ? 'instant' : 'smooth', block: 'start' });
    history.replaceState(null, '', '#' + group.id);
  }

  if (categorySelect) {
    categorySelect.addEventListener('change', function () {
      var category = categorySelect.value;
      afterInput(function () { jumpToCategory(category); });
    });
  }

  // All URLs come from the same validated list as the static dataset page.
  // Keep a normal link to that page if the optional table asset did not load.
  function mountFiles(card, files) {
    var slot = files.querySelector('[data-opening-help]');
    if (slot) slot.replaceWith(document.getElementById('openingHelp').content.cloneNode(true));
    var wrap = files.querySelector('[data-file-list]');
    if (!wrap) return;
    var list = window.indiaGeodataFiles && window.indiaGeodataFiles[card.id];
    if (!Array.isArray(list) || !list.length) {
      var fallback = document.createElement('a');
      fallback.href = card.querySelector('.dataset-title a').href + '#dataset-files';
      fallback.textContent = 'View all downloads on the dataset page';
      wrap.replaceWith(fallback);
      return;
    }
    var body = wrap.querySelector('tbody');
    list.forEach(function (file) {
      var row = body.insertRow();
      row.insertCell().textContent = file[0];
      var tag = document.createElement('span');
      tag.className = 'tag tag-' + file[1].replace(/\./g, '');
      tag.textContent = file[1] === 'shapefile' ? 'Shapefile component' :
        file[1] === 'zip-part' ? 'ZIP part' : file[1];
      row.insertCell().appendChild(tag);
      row.insertCell().textContent = file[2];
      var link = document.createElement('a');
      link.href = file[3];
      link.className = 'btn-file-dl';
      link.textContent = 'Download';
      link.setAttribute('aria-label', 'Download ' + file[0]);
      row.insertCell().appendChild(link);
    });
    initDownloads(card);
  }

  function setExpanded(card, expanded) {
    var files = card.querySelector('.dataset-files');
    if (!expanded && files.contains(document.activeElement)) {
      card.querySelector('.expand-card-btn').focus();
    }
    // Mount once. Collapsing must preserve selections and active downloads.
    var template = expanded && files.querySelector('template');
    if (template) {
      template.replaceWith(template.content);
      mountFiles(card, files);
    }
    files.hidden = !expanded;
    card.classList.toggle('expanded', expanded);
    card.querySelectorAll('.expand-card-btn').forEach(function (control) {
      control.setAttribute('aria-expanded', String(expanded));
    });
    var btn = card.querySelector('.expand-card-btn');
    if (btn) {
      btn.setAttribute('aria-label', (expanded ? 'Close downloads for ' : 'Downloads for ') + card.querySelector('.dataset-title').textContent);
    }
  }

  function collapseAllExcept(keepCard) {
    cards.forEach(function (c) {
      if (c !== keepCard && c.classList.contains('expanded')) {
        setExpanded(c, false);
      }
    });
  }

  // --- Expand / Collapse (accordion) ---
  document.addEventListener('click', function (e) {
    var expandBtn = e.target.closest('.expand-card-btn');
    if (expandBtn) {
      var card = expandBtn.closest('.dataset-card');
      if (card) {
        var opening = !card.classList.contains('expanded');
        collapseAllExcept(card);
        setExpanded(card, opening);
        if (opening) card.scrollIntoView({ behavior: reducedMotion.matches ? 'instant' : 'smooth', block: 'nearest' });
      }
    }
  });

  var search = document.getElementById('catalogSearch');
  var status = document.getElementById('searchStatus');
  var groups = Array.from(document.querySelectorAll('.category-group'));
  var previous = null;
  var list = document.getElementById('datasetList');
  function normalize(text) {
    return text.toLowerCase().replace(/[-_/]/g, ' ').trim();
  }
  var sections = groups.map(function (group) {
    var entries = Array.from(group.querySelectorAll('.dataset-card'), function (card) {
      var words = normalize([card.id, card.dataset.aliases, card.querySelector('.dataset-header').textContent,
        card.querySelector('.dataset-sources').textContent].join(' '));
      return { card: card, words: words };
    });
    return { group: group, content: group.querySelector('.category-content'), entries: entries };
  });
  // Paint typed text or a selection before laying out results. Only the
  // latest action should run, including when Escape or a deep link wins.
  var inputFrame, inputTimer;
  function cancelInput() {
    cancelAnimationFrame(inputFrame);
    clearTimeout(inputTimer);
  }
  function afterInput(action) {
    cancelInput();
    inputFrame = requestAnimationFrame(function () {
      inputTimer = setTimeout(action, 0);
    });
  }

  function filterCards() {
    var query = normalize(search.value);
    var terms = query.split(/\s+/);
    var matches = 0;
    if (!query && !previous) return;
    if (!previous) previous = groups.filter(function (group) { return group.open; });
    list.classList.toggle('searching', !!query);
    sections.forEach(function (section) {
      var found = 0;
      section.entries.forEach(function (entry) {
        var match = !query || terms.every(function (term) { return entry.words.includes(term); });
        var hide = !match;
        if (entry.card.hidden !== hide) entry.card.hidden = hide;
        if (match) found++;
      });
      matches += found;
      var group = section.group;
      var hidden = !!query && !found;
      var open = query ? !hidden : previous.includes(group);
      if (group.hidden !== hidden) group.hidden = hidden;
      if (group.open !== open) {
        group.classList.add('category-jump');
        group.open = open;
        section.content.inert = !open;
      }
    });
    if (!query) previous = null;
    status.hidden = !query;
    status.textContent = matches ? matches + (matches === 1 ? ' dataset' : ' datasets') :
      'No matching datasets. Try a shorter name or a different spelling.';
  }
  function clearSearch() {
    cancelInput();
    if (search.value || previous) {
      search.value = '';
      filterCards();
    }
  }
  search.disabled = false;
  search.addEventListener('input', function () { afterInput(filterCards); });
  search.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') clearSearch();
  });

  // --- Hash routing ---
  // Category links open that section. Dataset links also reveal its downloads.
  function handleHash() {
    clearSearch();
    var target = document.getElementById(window.location.hash.slice(1));
    if (target && target.dataset.categoryTarget) target = document.getElementById(target.dataset.categoryTarget);
    if (target && target.classList.contains('category-group')) {
      revealCategory(target);
      target.scrollIntoView({ behavior: 'instant', block: 'start' });
    } else if (target && target.classList.contains('dataset-card')) {
      revealCategory(target.closest('.category-group'));
      collapseAllExcept(target);
      setExpanded(target, true);
      target.scrollIntoView({ behavior: 'instant', block: 'start' });
    } else if (categorySelect) {
      categorySelect.value = '';
    }
  }

  handleHash();
  window.addEventListener('hashchange', handleHash);
})();
