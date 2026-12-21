const test = require('node:test');
const assert = require('node:assert/strict');
const { validateFiles } = require('../apps/shell/files-core.js');

test('requires files selected explicitly by the user', () => {
  assert.throws(() => validateFiles([]), /Select at least one file/);
});
test('caps batch sizes before reading data', () => {
  assert.throws(() => validateFiles(Array.from({length:101},()=>({size:1,name:'x'}))), /no more than 100/);
});
test('rejects files over the local per-file size limit', () => {
  assert.throws(() => validateFiles([{size:100*1024*1024+1,name:'large.bin'}]), /100 MB/);
});
test('caps total import batch size', () => {
  assert.throws(() => validateFiles(Array.from({length:6},()=>({size:100*1024*1024,name:'large.bin'}))), /500 MB/);
});
test('accepts a user-selected file within limits', () => {
  assert.equal(validateFiles([{size:1024,name:'note.txt'}]), true);
});
