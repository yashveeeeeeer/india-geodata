(function (root) {
  'use strict';
  const layers = {
    major_lease_concessions: { label: 'Major leases', count: 2575, color: '#9a3412' },
    minor_lease_concessions: { label: 'Minor leases', count: 36864, color: '#0369a1' },
    auctioned_reserved_mineral_blocks: { label: 'Auctioned / reserved blocks', count: 236, color: '#6d28d9' }
  };
  const radians = Math.PI / 180;
  const mercator = lat => Math.log(Math.tan(Math.PI / 4 + lat * radians / 2));
  const scale = 1000 / (35 * radians);
  // Planar ring drawing avoids spherical winding assumptions. Source coordinates stay unchanged.
  function project(coordinate) {
    return [(coordinate[0] - 65) * radians * scale, (mercator(38) - mercator(coordinate[1])) * scale];
  }
  function polygons(geometry) { return geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates; }
  function bounds(geometry) {
    const result = [Infinity, Infinity, -Infinity, -Infinity];
    for (const polygon of polygons(geometry)) for (const ring of polygon) for (const coordinate of ring) {
      const [x, y] = project(coordinate);
      result[0] = Math.min(result[0], x); result[1] = Math.min(result[1], y);
      result[2] = Math.max(result[2], x); result[3] = Math.max(result[3], y);
    }
    return result;
  }
  function label(value) { return value == null || !String(value).trim() ? 'UNASSIGNED' : String(value).trim().replace(/\s+/g, ' ').toUpperCase(); }
  function matches(properties, state, district) { return (!state || label(properties.state) === state) && (!district || label(properties.district) === district); }
  function choices(features, field, state = '') { return [...new Set(features.filter(f => !state || label(f.properties.state) === state).map(f => label(f.properties[field])))].sort(); }
  function contains(geometry, point) {
    return polygons(geometry).some(polygon => {
      let inside = false;
      for (const ring of polygon) {
        for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
          const a = project(ring[i]), b = project(ring[j]);
          if (((a[1] > point[1]) !== (b[1] > point[1])) && point[0] < (b[0] - a[0]) * (point[1] - a[1]) / (b[1] - a[1]) + a[0]) inside = !inside;
        }
      }
      return inside;
    });
  }
  function validate(collection, key) {
    if (!layers[key] || collection.type !== 'FeatureCollection' || collection.features.length !== layers[key].count) throw new Error('Unexpected layer inventory');
    const ids = new Set();
    for (const f of collection.features) {
      const id = f.properties.gid;
      if (!Number.isInteger(id) || id < 1 || id > layers[key].count || ids.has(id) || f.id !== id || f.geometry.type !== 'MultiPolygon') throw new Error('Unexpected source feature');
      ids.add(id);
    }
    return collection.features;
  }
  const api = { layers, project, polygons, bounds, label, matches, choices, contains, validate };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.IGDMining = api;
})(typeof window === 'undefined' ? globalThis : window);
