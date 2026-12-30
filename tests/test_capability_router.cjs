const assert = require('node:assert/strict');
const router = require('../apps/shell/capability-router.js');
const cases = [
  ['Install WhatsApp', 'store'],
  ['Open Google Chrome', 'chrome'],
  ['Open OpenUltron voice assistant', 'openultron'],
  ['Use MasterPeon nmap', 'masterpeon'],
  ['Open Jarvis OS workforce dashboard', 'javis'],
  ['Start Jarvis voice assistant', 'jarvis'],
  ['Create a hologram concept', 'hologram'],
  ['Look up 8.8.8.8 in Censys', 'censys'],
  ['Monitor my assets', 'asset-monitor'],
  ['Find aircraft near my location with ADSB.lol', 'adsb'],
  ['Open Broadcastify public radio feed', 'broadcastify'],
  ['Search WiGLE.net wireless mapping', 'wigle'],
  ['Use Overpass Turbo for map data', 'overpass'],
  ['Run TinEye reverse image search', 'tineye'],
  ['Inspect photo EXIF with Jimpl', 'jimpl'],
  ['Run Forensically image analysis', 'forensically'],
  ['Find archived page on Wayback Machine', 'wayback'],
  ['Scan this URL with URLScan.io', 'urlscan'],
  ['Check trackers with Blacklight', 'blacklight'],
  ['Create a CanaryToken', 'canarytokens'],
  ['Search my cloud bucket with GrayHatWarfare', 'grayhat'],
];
for (const [request, expected] of cases) {
  assert.equal(router.resolve(request)?.id, expected, request);
}
assert.deepEqual(router.suggestInputs('adsb', 'Find aircraft near 4.8156, 7.0498'), { latitude: '4.8156', longitude: '7.0498' });
assert.deepEqual(router.suggestInputs('overpass', 'Find hospitals near Port Harcourt'), { term: 'hospitals', location: 'Port Harcourt' });
assert.equal(router.suggestInputs('overpass', '[out:json]; node[amenity="library"]; out 50;').overpassQL, '[out:json]; node[amenity="library"]; out 50;');
assert.equal(router.suggestInputs('wayback', 'Find archived https://example.org/page on Wayback').url, 'https://example.org/page');
assert.equal(router.suggestInputs('censys', 'Look up 8.8.8.8 in Censys').host, '8.8.8.8');
assert.deepEqual(router.suggestInputs('grayhat', 'Search bucket my-assets-bucket for invoices'), { bucket: 'my-assets-bucket', keywords: 'invoices' });
assert.deepEqual(router.suggestInputs('canarytokens', 'Create an AWS credential decoy for staging deployment'), { purpose: 'AWS credential decoy', memo: 'staging deployment' });
assert.deepEqual(router.suggestInputs('canarytokens', 'Create DNS hostname token'), { purpose: 'DNS hostname' });
assert.deepEqual(router.suggestInputs('store', 'Install WhatsApp'), { appQuery: 'WhatsApp' });
assert.equal(router.resolve(''), null);
assert.equal(router.resolve('tell me a joke'), null);
const installed = [{ id: 'game.desktop', name: 'Example Game' }, { id: 'org.example.Editor', name: 'Editor' }];
assert.equal(router.matchInstalledAppRequest('open Example Game', installed)?.id, 'game.desktop');
assert.equal(router.matchInstalledAppRequest('please launch the game called Example Game', installed)?.id, 'game.desktop');
assert.equal(router.matchInstalledAppRequest('run app named Editor', installed)?.id, 'org.example.Editor');
assert.equal(router.matchInstalledAppRequest('tell me about Example Game', installed), null);
assert.equal(router.matchInstalledAppRequest('open missing game', installed), null);
assert.equal(router.all().length, 21);
console.log('capability routing passed');
