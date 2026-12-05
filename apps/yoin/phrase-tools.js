// All time coordinates are seconds. MIDI uses a fixed 120 BPM timeline, 480 PPQ.
const PhraseTools = (() => {
  function energy(ch, first, count) {
    let sum = 0;
    for (const lane of ch) {
      for (let i = first; i < first + count; i++) sum += lane[i] * lane[i];
    }
    return sum / (count * ch.length);
  }

  // Match the shape of the short-time energy curve. Flat or ambiguous material
  // must be located by ear; its highest correlation is not a reliable position.
  function locate(a, b, rate) {
    const hop = Math.round(rate * .02);
    const envelope = ch => Float64Array.from({length: Math.floor(ch[0].length / hop)},
      (_, i) => Math.log(1e-9 + energy(ch, i * hop, hop)));
    const ref = envelope(a), track = envelope(b);
    const mean = ref.reduce((s,v) => s + v, 0) / ref.length;
    const centered = ref.map(v => v - mean);
    const power = centered.reduce((s,v) => s + v*v, 0);
    if (power < .015 * ref.length || track.length < ref.length) return null;
    const scores = new Float64Array(track.length - ref.length + 1);
    let best = 0;
    for (let j = 0; j < scores.length; j++) {
      let dot=0, sum=0, squares=0;
      for (let i=0;i<ref.length;i++) {
        const value=track[j+i];
        dot+=centered[i]*value; sum+=value; squares+=value*value;
      }
      scores[j] = dot / Math.sqrt(Math.max(1e-15, power * (squares - sum*sum/ref.length)));
      if (scores[j] > scores[best]) best=j;
    }
    if (scores[best]<.72 || scores.some((v,j)=>Math.abs(j-best)>10 && v>scores[best]-.04)) return null;
    return best*hop/rate;
  }

  // Normalized squared difference (YIN). Downsample short monophonic clips
  // before searching lags so analysis fits a browser frame budget.
  function notes(ch, rate) {
    const step=Math.max(1,Math.round(rate/8000)), hz=rate/step;
    const mono=Float32Array.from({length:Math.floor(ch[0].length/step)},(_,i)=>{
      let sum=0;
      for(const lane of ch) for(let j=0;j<step;j++) sum+=lane[i*step+j];
      return sum/(ch.length*step);
    });
    const win=Math.round(hz*.035), hop=Math.round(hz*.01);
    const max=Math.ceil(hz/65), min=Math.floor(hz/1050);
    const frames=[];
    for(let i=0;i+win+max<=mono.length;i+=hop){
      let level=0;
      for(let j=0;j<win;j++)level+=mono[i+j]**2;
      let pitch=-1;
      if(level/win>1e-6){
        const diff=new Float32Array(max+1);
        let running=0;
        for(let lag=1;lag<=max;lag++){
          let d=0;
          for(let j=0;j<win;j++)d+=(mono[i+j]-mono[i+j+lag])**2;
          running+=d;diff[lag]=running ? lag*d/running : 1;
          if(lag>min+1 && diff[lag-1]<.17 && diff[lag]>=diff[lag-1]){
            pitch=Math.round(69+12*Math.log2(hz/(lag-1)/440));break;
          }
        }
      }
      frames.push(pitch);
    }
    const result=[];
    for(let i=0;i<frames.length;){
      let j=i+1;
      while(j<frames.length && frames[j]===frames[i])j++;
      if(j-i>=5 && frames[i]>=0) result.push({start:i*hop/hz,end:j*hop/hz,pitch:frames[i],lyric:''});
      i=j;
    }
    return result;
  }
  function midi(rows) {
    const bytes=[0,255,81,3,7,161,32], encoder=new TextEncoder();
    function variable(n){
      const v=[n&127];
      while((n=Math.floor(n/128))) v.unshift((n&127)|128);
      bytes.push(...v);
    }
    let last=0;
    for(const row of rows){
      const tick=Math.round(row.start*960), end=Math.max(tick+1,Math.round(row.end*960));
      variable(tick-last);
      if(row.lyric){
        const lyric=encoder.encode(row.lyric);
        bytes.push(255,5);variable(lyric.length);bytes.push(...lyric,0);
      }
      bytes.push(144,row.pitch,90);variable(end-tick);bytes.push(128,row.pitch,0);last=end;
    }
    bytes.push(0,255,47,0);
    const n=bytes.length;
    return Uint8Array.from([77,84,104,100,0,0,0,6,0,0,0,1,1,224,77,84,114,107,n>>>24,(n>>>16)&255,(n>>>8)&255,n&255,...bytes]);
  }
  return {energy,locate,notes,midi};
})();
