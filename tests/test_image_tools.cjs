const test = require('node:test');
const assert = require('node:assert/strict');
const { analyze, compare, forensicVisuals } = require('../apps/shell/image-tools.js');

function file(name, type='image/png') {
  const b = new Blob([new Uint8Array([1,2,3,4])], { type });
  Object.defineProperty(b, 'name', { value: name });
  return b;
}

test('rejects unsupported formats before any decode attempt', async () => {
  await assert.rejects(() => analyze(file('script.svg', 'image/svg+xml')), /JPEG, PNG, or WebP/);
});
test('local analysis and pair comparison report bounded characteristics', async () => {
  const oldBitmap = global.createImageBitmap, oldDocument = global.document;
  global.createImageBitmap = async () => ({ width: 2, height: 2, close() {} });
  global.document = { createElement: () => ({ width: 0, height: 0, getContext: () => ({ drawImage() {}, getImageData: () => {
    const data = new Uint8ClampedArray(9 * 8 * 4);
    for (let i = 0; i < data.length; i += 4) { data[i] = 60; data[i + 1] = 90; data[i + 2] = 120; data[i + 3] = 255; }
    return { data };
  } }) }) };
  try {
    const a = file('a.png'), b = file('b.png');
    const result = await analyze(a);
    assert.equal(result.width, 2); assert.deepEqual(result.averageRgb, [60,90,120]);
    const similarity = await compare(a, b);
    assert.equal(similarity.similarityPercent, 100);
    assert.equal(similarity.differenceBits, 0);
    assert.match(similarity.method, /not identity or provenance/);
  } finally {
    if (oldBitmap === undefined) delete global.createImageBitmap; else global.createImageBitmap = oldBitmap;
    if (oldDocument === undefined) delete global.document; else global.document = oldDocument;
  }
});
test('forensic visualizations are local, bounded, and include an explicit interpretation limit', async () => {
  const oldBitmap = global.createImageBitmap, oldDocument = global.document;
  global.createImageBitmap = async () => ({ width: 4, height: 4, close() {} });
  const pixels = new Uint8ClampedArray(4 * 4 * 4);
  for (let i = 0; i < pixels.length; i += 4) { pixels[i] = 90; pixels[i+1] = 100; pixels[i+2] = 110; pixels[i+3] = 255; }
  const context = { drawImage() {}, getImageData: () => ({ data: pixels }), createImageData: (w,h) => ({ data: new Uint8ClampedArray(w*h*4) }), putImageData() {} };
  global.document = { createElement: () => ({ width: 0, height: 0, getContext: () => context, toBlob: cb => cb(new Blob(['jpeg'], {type:'image/jpeg'})), toDataURL: () => 'data:image/png;base64,AAAA' }) };
  try {
    const result = await forensicVisuals(file('local.png'));
    assert.equal(result.width, 4); assert.equal(result.height, 4);
    assert.match(result.elaDataUrl, /^data:image\/png/);
    assert.match(result.edgeDataUrl, /^data:image\/png/);
    assert.match(result.noiseDataUrl, /^data:image\/png/);
    assert.match(result.cloneDataUrl, /^data:image\/png/);
    assert.ok(Array.isArray(result.possibleClonePairs));
    assert.match(result.method, /not proof/);
  } finally {
    if (oldBitmap === undefined) delete global.createImageBitmap; else global.createImageBitmap = oldBitmap;
    if (oldDocument === undefined) delete global.document; else global.document = oldDocument;
  }
});
