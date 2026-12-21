const test=require('node:test');
const assert=require('node:assert/strict');
const {encodeMono16kWav}=require('../apps/shell/speaker-audio.js');

test('encodes mono 16 kHz PCM WAV with valid RIFF lengths',()=>{
  const samples=new Float32Array(16000*3).fill(0.25),wav=encodeMono16kWav(samples,16000),view=new DataView(wav);
  assert.equal(wav.byteLength,44+16000*3*2);
  assert.equal(String.fromCharCode(...new Uint8Array(wav,0,4)),'RIFF');
  assert.equal(view.getUint32(24,true),16000);
  assert.equal(view.getUint16(22,true),1);
  assert.equal(view.getUint32(40,true),16000*3*2);
});
test('resamples common microphone rates and rejects too-short or invalid input',()=>{
  const samples=new Float32Array(44100*2).fill(-0.5),wav=encodeMono16kWav(samples,44100);
  assert.equal(wav.byteLength,44+32000*2);
  assert.throws(()=>encodeMono16kWav(new Float32Array(1000),16000),/between two and twenty/);
  assert.throws(()=>encodeMono16kWav([],0),/Invalid audio/);
});
test('clamps out-of-range samples and writes signed PCM correctly',()=>{
  const samples=new Float32Array(16000*2).fill(2),wav=encodeMono16kWav(samples,16000),view=new DataView(wav);
  assert.equal(view.getInt16(44,true),32767);
});
