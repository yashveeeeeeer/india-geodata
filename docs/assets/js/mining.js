(function () {
  'use strict';
  const root = document.getElementById('preview');
  if (!root) return;
  const get = id => document.getElementById('mining-' + id);
  const status = get('status');
  if (!window.d3 || !window.IGDMining) {
    status.textContent = 'Map tools could not load. Reload the page to retry; the downloads above remain available.';
    return;
  }
  const core = window.IGDMining, canvas = get('map'), context = canvas.getContext('2d');
  const layer = get('layer'), state = get('state'), district = get('district');
  const cache = new Map();
  let records = [], filtered = [], outline = [], selected = null, generation = 0;
  let activeKey = layer.value, width = 900, height = 550, transform = d3.zoomIdentity, frame = null;
  const national = [...core.project([66, 38]), ...core.project([99, 6])];
  function pathFor(geometry) {
    const path = new Path2D();
    for (const polygon of core.polygons(geometry)) for (const ring of polygon) {
      ring.forEach((c, i) => { const p = core.project(c); if (i) path.lineTo(...p); else path.moveTo(...p); });
      path.closePath();
    }
    return path;
  }
  function prepare(feature) { return { feature, bounds: core.bounds(feature.geometry), path: pathFor(feature.geometry) }; }
  function visible(b) { return b[2] * transform.k + transform.x >= 0 && b[0] * transform.k + transform.x <= width && b[3] * transform.k + transform.y >= 0 && b[1] * transform.k + transform.y <= height; }
  function tiny(record) { const b = record.bounds; return Math.max(b[2] - b[0], b[3] - b[1]) * transform.k < 5; }
  function center(record) { const b = record.bounds; return [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]; }
  function paint(record, highlight) {
    if (!visible(record.bounds)) return;
    context.fillStyle = highlight ? '#fbbf24' : core.layers[activeKey].color;
    context.strokeStyle = highlight ? '#111827' : core.layers[activeKey].color;
    if (tiny(record)) {
      context.beginPath(); context.arc(...center(record), (highlight ? 5 : 2) / transform.k, 0, Math.PI * 2);
      context.globalAlpha = highlight ? 1 : .75; context.fill();
      if (highlight) { context.lineWidth = 1.5 / transform.k; context.stroke(); }
    } else {
      context.globalAlpha = highlight ? .7 : .3; context.fill(record.path, 'evenodd');
      context.globalAlpha = 1; context.lineWidth = (highlight ? 2 : 1.1) / transform.k; context.stroke(record.path);
    }
  }
  function render() {
    frame = null;
    const ratio = window.devicePixelRatio || 1;
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    context.globalAlpha = 1; context.clearRect(0, 0, width, height);
    context.translate(transform.x, transform.y); context.scale(transform.k, transform.k);
    context.fillStyle = '#fff'; context.strokeStyle = '#b6c5d2'; context.lineWidth = .7 / transform.k;
    for (const item of outline) if (visible(item.bounds)) { context.fill(item.path, 'evenodd'); context.stroke(item.path); }
    for (const item of filtered) paint(item, false);
    if (selected) paint(selected, true);
    context.globalAlpha = 1;
  }
  function schedule() { if (!frame) frame = requestAnimationFrame(render); }
  const zoom = d3.zoom().scaleExtent([.2, 50000]).on('zoom', event => { transform = event.transform; schedule(); });
  const surface = d3.select(canvas).call(zoom);
  function fit(items = filtered) {
    const showIndia = items === filtered && !state.value && !district.value;
    const b = items.length && !showIndia ? items.reduce((a, r) => [Math.min(a[0], r.bounds[0]), Math.min(a[1], r.bounds[1]), Math.max(a[2], r.bounds[2]), Math.max(a[3], r.bounds[3])], [Infinity, Infinity, -Infinity, -Infinity]) : national;
    const k = Math.min(50000, .86 * Math.min(width / Math.max(.001, b[2] - b[0]), height / Math.max(.001, b[3] - b[1])));
    surface.call(zoom.transform, d3.zoomIdentity.translate(width / 2 - (b[0] + b[2]) * k / 2, height / 2 - (b[1] + b[3]) * k / 2).scale(k));
  }
  function resize() {
    width = canvas.clientWidth; height = canvas.clientHeight;
    canvas.width = Math.round(width * (window.devicePixelRatio || 1)); canvas.height = Math.round(height * (window.devicePixelRatio || 1));
    fit(selected ? [selected] : filtered);
  }
  new ResizeObserver(resize).observe(canvas);
  get('zoom-in').addEventListener('click', () => surface.call(zoom.scaleBy, 2));
  get('zoom-out').addEventListener('click', () => surface.call(zoom.scaleBy, .5));
  get('fit').addEventListener('click', () => fit());
  canvas.addEventListener('keydown', event => {
    const directions = { ArrowLeft: [60, 0], ArrowRight: [-60, 0], ArrowUp: [0, 60], ArrowDown: [0, -60] };
    if (directions[event.key]) { event.preventDefault(); surface.call(zoom.translateBy, ...directions[event.key].map(n => n / transform.k)); }
    else if (['+', '=', '-', 'Home'].includes(event.key)) { event.preventDefault(); if (event.key === 'Home') fit(); else surface.call(zoom.scaleBy, event.key === '-' ? .5 : 2); }
  });
  function options(select, labels, all) {
    select.replaceChildren(new Option(all, ''));
    labels.forEach(label => select.add(new Option(label, label)));
  }
  function describe(item) {
    selected = item;
    const p = item.feature.properties;
    const parts = [core.layers[activeKey].label + ' | Source gid ' + p.gid, p.block_name, p.mineral_na, p.district, p.state, p.mine_code ? 'Mine code: ' + p.mine_code : null, p.source_geometry_valid === false ? 'Source geometry has a validation issue; retained unchanged.' : null];
    get('feature').textContent = parts.filter(Boolean).join(' · ');
    get('gid').value = p.gid;
    schedule();
  }
  canvas.addEventListener('click', event => {
    if (event.defaultPrevented) return;
    const point = transform.invert(d3.pointer(event, canvas)), tolerance = 7 / transform.k;
    const candidates = filtered.filter(r => { const b = r.bounds; return point[0] >= b[0] - tolerance && point[0] <= b[2] + tolerance && point[1] >= b[1] - tolerance && point[1] <= b[3] + tolerance; });
    const distance = r => Math.hypot(...center(r).map((v, i) => v - point[i]));
    const hit = candidates.find(r => !tiny(r) && core.contains(r.feature.geometry, point)) || candidates.filter(r => tiny(r) && distance(r) <= tolerance).sort((a, b) => distance(a) - distance(b))[0];
    if (hit) describe(hit);
  });
  function filter() {
    selected = null;
    filtered = records.filter(r => core.matches(r.feature.properties, state.value, district.value));
    status.textContent = filtered.length.toLocaleString('en-IN') + ' of ' + core.layers[activeKey].count.toLocaleString('en-IN') + ' polygons shown';
    get('feature').textContent = 'Select a polygon or enter its source gid to view details.';
    fit();
  }
  state.addEventListener('change', () => { options(district, core.choices(records.map(r => r.feature), 'district', state.value), 'All districts'); filter(); });
  district.addEventListener('change', filter);
  get('find').addEventListener('submit', event => {
    event.preventDefault();
    const id = Number(get('gid').value), item = records.find(r => r.feature.properties.gid === id);
    if (!item) { get('feature').textContent = 'No source gid ' + id + ' in this layer. IDs range from 1 to ' + core.layers[activeKey].count + '.'; return; }
    state.value = core.label(item.feature.properties.state);
    options(district, core.choices(records.map(r => r.feature), 'district', state.value), 'All districts');
    district.value = core.label(item.feature.properties.district);
    filter(); describe(item); fit([item]);
  });
  async function load() {
    const token = ++generation, key = layer.value;
    activeKey = key; records = []; filtered = []; selected = null;
    options(state, [], 'All states'); options(district, [], 'All districts');
    state.disabled = district.disabled = get('find-button').disabled = true;
    get('retry').hidden = true;
    get('feature').textContent = 'Select a polygon or enter its source gid to view details.';
    get('legend').textContent = core.layers[key].label;
    get('legend-dot').style.background = core.layers[key].color;
    status.textContent = 'Loading ' + core.layers[key].label.toLowerCase() + '…';
    root.setAttribute('aria-busy', 'true'); schedule();
    try {
      if (!cache.has(key)) cache.set(key, fetch(root.dataset.source + '/' + key + '.geojson').then(response => {
        if (!response.ok) throw new Error('HTTP ' + response.status);
        return response.json();
      }).then(data => core.validate(data, key).map(prepare)).catch(error => { cache.delete(key); throw error; }));
      const result = await cache.get(key);
      if (token !== generation) return;
      records = result;
      options(state, core.choices(records.map(r => r.feature), 'state'), 'All states');
      options(district, core.choices(records.map(r => r.feature), 'district'), 'All districts');
      state.disabled = district.disabled = get('find-button').disabled = false;
      filter();
    } catch (error) {
      if (token !== generation) return;
      status.textContent = 'This layer could not load. Retry or use its download above.';
      get('retry').hidden = false;
    } finally { if (token === generation) root.removeAttribute('aria-busy'); }
  }
  layer.addEventListener('change', load);
  get('retry').addEventListener('click', load);
  document.querySelectorAll('[data-preview]').forEach(link => link.addEventListener('click', () => { layer.value = link.dataset.preview; load(); }));
  if (window.topojson) fetch(root.dataset.outline).then(r => { if (!r.ok) throw new Error('Outline unavailable'); return r.json(); }).then(data => {
    outline = topojson.feature(data, Object.values(data.objects)[0]).features.map(prepare); schedule();
  }).catch(() => { get('map-help').append(' Background state outlines could not load; mining coordinates are still shown.'); });
  resize(); load();
})();
