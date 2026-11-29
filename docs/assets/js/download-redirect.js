(function () {
  'use strict';
  const base = document.getElementById('downloadRedirect').dataset.baseurl;
  const hash = location.hash.slice(1);
  const name = new URLSearchParams(hash).get('collection') || hash;
  const routes = { 'admin-districts': 'districts', 'infra-rural-roads': 'rural-roads', 'infra-pmgsy-roads': 'pmgsy-roads' };
  location.replace(Object.hasOwn(routes, name) ? base + '/downloads/' + routes[name] + '/' + location.hash : base + '/');
}());
