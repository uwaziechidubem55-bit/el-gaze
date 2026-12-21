const assert = require('node:assert/strict');
const { build } = require('../apps/shell/hologram-core.js');
const html = build('<script>alert(1)</script>', 'Concept caption');
assert.match(html, /Concept caption/);
assert.doesNotMatch(html, /<script>alert/);
assert.match(html, /cannot produce a true free-space hologram/);
assert.equal((build('x').match(/<svg/g)||[]).length, 4);
console.log('Hologram core checks passed');
