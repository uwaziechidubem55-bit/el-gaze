const test = require('node:test');
const assert = require('node:assert/strict');
const { extractExif } = require('../apps/shell/research-metadata.js');

function jpegWithMake(make) {
  const text = Buffer.from(make + '\0');
  const tiff = Buffer.alloc(8 + 2 + 12 + 4 + text.length);
  tiff.write('II', 0); tiff.writeUInt16LE(42, 2); tiff.writeUInt32LE(8, 4);
  tiff.writeUInt16LE(1, 8);
  const e = 10; tiff.writeUInt16LE(0x010f, e); tiff.writeUInt16LE(2, e + 2);
  tiff.writeUInt32LE(text.length, e + 4); tiff.writeUInt32LE(26, e + 8);
  tiff.writeUInt32LE(0, 22); text.copy(tiff, 26);
  const exif = Buffer.concat([Buffer.from('Exif\0\0'), tiff]);
  const len = exif.length + 2;
  return Buffer.concat([Buffer.from([0xff,0xd8,0xff,0xe1,(len >> 8)&255,len&255]), exif, Buffer.from([0xff,0xd9])]);
}

test('extracts common EXIF camera make from a local JPEG byte buffer', () => {
  assert.deepEqual(extractExif(jpegWithMake('Acme Camera')), { 'Camera make': 'Acme Camera' });
});
test('returns empty metadata for malformed or unsupported files', () => {
  assert.deepEqual(extractExif(new Uint8Array([1,2,3,4])), {});
});
test('ignores invalid TIFF byte order safely', () => {
  const malformed = jpegWithMake('bad'); malformed[12] = 0;
  assert.deepEqual(extractExif(malformed), {});
});
