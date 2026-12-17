const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const root = path.join(__dirname, '..');

test('authored website copy and dataset metadata use the publishing punctuation rule', () => {
  const files = execFileSync('git', ['ls-files', 'docs', 'data'], { cwd: root, encoding: 'utf8' }).trim().split('\n');
  const bad = [];
  for (const file of files) {
    if (file.includes('/vendor/') && !file.endsWith('/README.md')) continue;
    const authored = file.startsWith('docs/') && /\.(html|md|css|js|yml|json)$/.test(file) ||
      /\/(metadata\.json|manifest\.json|README\.md|SOURCES\.md|TERMS\.md|GIS\.md)$/.test(file);
    if (!authored) continue;
    const text = fs.readFileSync(path.join(root, file), 'utf8');
    if (text.includes(String.fromCharCode(8212)) || /&mdash;|&#8212;|&#x2014;|\\u2014/i.test(text)) bad.push(file);
  }
  assert.deepEqual(bad, [], 'Use a space, two hyphens and a space in authored copy');
});

test('a layout that measures visits also discloses analytics in its footer', () => {
  const layout = fs.readFileSync(path.join(root, 'docs/_layouts/default.html'), 'utf8');
  if (!layout.includes('data-cf-beacon=')) return;
  const footer = layout.match(/<footer\b[^>]*>([\s\S]*?)<\/footer>/);
  assert.ok(footer && footer[1].includes('Cloudflare Web Analytics'), 'Missing analytics disclosure');
  assert.match(footer[1], /<a href="https:\/\/developers\.cloudflare\.com\/web-analytics\/about\/"[^>]*>Analytics<\/a>/);
  assert.doesNotMatch(footer[1], /to count page views and visits without tracking cookies/);
});
