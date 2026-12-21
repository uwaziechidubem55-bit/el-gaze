const test = require('node:test');
const assert = require('node:assert/strict');
const { answer } = require('../apps/shell/assistant-core.js');

test('local help returns setup instructions without network dependency', () => {
  assert.match(answer('How do I install terminal security tools?'), /el-gaze setup list/);
  assert.match(answer('How do I install terminal security tools?'), /asks before installing/);
});
test('local help gives working local metadata inspection instructions', () => {
  assert.match(answer('How do I inspect metadata?'), /el-gaze research metadata/);
});
test('local help explains consent-gated CanaryTokens handoff', () => {
  assert.match(answer('How do CanaryTokens work?'), /external handoff/);
});
test('local help explains MasterPeon authentication, consent, and command risk', () => {
  assert.match(answer('Does EL integrate MasterPeon?'), /arbitrary shell commands/);
});
test('local help explains Overpass query limits and disclosure', () => {
  assert.match(answer('How does Overpass work?'), /bounded time\/size/);
});
test('local help covers Javis service launch and login', () => {
  assert.match(answer('How do I start Javis OS?'), /authenticated local dashboard/);
});
test('local help describes experimental voice matching safely', () => {
  assert.match(answer('Can EL identify my speaker with a voice profile?'), /ECAPA-TDNN/);
  assert.match(answer('Can EL identify my speaker with a voice profile?'), /replay\/deepfake attacks/);
});
test('unknown questions get a bounded response', () => {
  assert.match(answer('What is the weather?'), /verified local answer/);
});
test('blank question prompts for input', () => {
  assert.match(answer('   '), /Type a question/);
});
