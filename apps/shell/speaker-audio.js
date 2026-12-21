/* Small deterministic PCM encoder used before local speaker verification. */
(function(root){
  'use strict';
  function encodeMono16kWav(samples,sourceRate){
    if(!samples||typeof samples.length!=='number'||!Number.isFinite(sourceRate)||sourceRate<8000||sourceRate>192000)throw new TypeError('Invalid audio sample buffer or sample rate.');
    const targetRate=16000,count=Math.floor(samples.length*targetRate/sourceRate),duration=count/targetRate;
    if(duration<2||duration>20)throw new RangeError('Record between two and twenty seconds of speech.');
    const buffer=new ArrayBuffer(44+count*2),view=new DataView(buffer),put=(offset,text)=>{for(let i=0;i<text.length;i++)view.setUint8(offset+i,text.charCodeAt(i))};
    put(0,'RIFF');view.setUint32(4,36+count*2,true);put(8,'WAVE');put(12,'fmt ');view.setUint32(16,16,true);view.setUint16(20,1,true);view.setUint16(22,1,true);view.setUint32(24,targetRate,true);view.setUint32(28,targetRate*2,true);view.setUint16(32,2,true);view.setUint16(34,16,true);put(36,'data');view.setUint32(40,count*2,true);
    for(let i=0;i<count;i++){const lo=Math.floor(i*sourceRate/targetRate),hi=Math.max(lo+1,Math.floor((i+1)*sourceRate/targetRate));let sum=0,n=0;for(let j=lo;j<Math.min(hi,samples.length);j++){const value=Number(samples[j]);if(Number.isFinite(value)){sum+=value;n++}}const normalized=Math.max(-1,Math.min(1,n?sum/n:0));view.setInt16(44+i*2,normalized<0?normalized*32768:normalized*32767,true)}
    return buffer;
  }
  root.ELGazeSpeakerAudio={encodeMono16kWav};
  if(typeof module!=='undefined'&&module.exports)module.exports=root.ELGazeSpeakerAudio;
})(typeof globalThis!=='undefined'?globalThis:this);
