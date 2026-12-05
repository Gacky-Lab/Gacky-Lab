// Yoin: local spectral decay, dynamics and stereo room processing.
const Yoin = (() => {
  const limit = (x, a, b) => Math.min(b, Math.max(a, x));
  const ratioDb = (a, b) => 10 * Math.log10((a + 1e-16) / (b + 1e-16));

  function wavInfo(buffer) {
    const d = new DataView(buffer);
    const tag = i => String.fromCharCode(...new Uint8Array(buffer, i, 4));
    if (buffer.byteLength < 44 || tag(0) !== 'RIFF' || tag(8) !== 'WAVE') throw Error('PCMまたはfloat形式のWAVを選んでください。');
    let fmt, offset, bytes;
    for (let i = 12; i + 8 <= buffer.byteLength;) {
      const size = d.getUint32(i+4,true), p = i+8;
      if (p + size > buffer.byteLength) throw Error('WAVが途中で切れています。');
      if (tag(i) === 'fmt ' && size >= 16) {
        let code = d.getUint16(p,true);
        if (code === 65534 && size >= 40) code = d.getUint16(p+24,true);
        fmt = [code,d.getUint16(p+2,true),d.getUint32(p+4,true),d.getUint16(p+12,true),d.getUint16(p+14,true)];
      }
      if (tag(i) === 'data' && offset === undefined) { offset = p; bytes = size; }
      i = p + size + (size & 1);
    }
    if (!fmt || !bytes) throw Error('有効な音声データを読み込めませんでした。');
    const [code, channels, rate, stride, bits] = fmt;
    if (!(channels === 1 || channels === 2) || rate < 32000 || rate > 96000 ||
        !(code === 1 && [16,24,32].includes(bits) || code === 3 && bits === 32) || stride !== bits/8*channels)
      throw Error('32〜96 kHzのモノ／ステレオWAV（PCM 16/24/32 bit、float32）に対応しています。');
    const frames = Math.floor(bytes / stride);
    if (frames < rate/2 || frames > 30e6) throw Error('0.5秒以上、3,000万サンプル以内のWAVを選んでください。');
    return {channels,rate,frames,code,bits,offset,little:true};
  }

  function aiffInfo(buffer){
    const d=new DataView(buffer);
    const tag=i=>d.getUint32(i);
    if(d.byteLength<12||tag(0)!==0x464f524d||tag(8)!==0x41494646)throw Error('非圧縮PCMのAIFFを選んでください。');
    let channels,rate,frames,bits,offset,bytes;
    for(let i=12;i+8<=d.byteLength;){
      const size=d.getUint32(i+4),p=i+8;
      if(p+size>d.byteLength)throw Error('AIFFが途中で切れています。');
      if(tag(i)===0x434f4d4d && size>=18){ // COMM
        channels=d.getUint16(p);frames=d.getUint32(p+2);bits=d.getUint16(p+6);
        const mantissa=d.getUint32(p+10)+d.getUint32(p+14)/2**32;
        rate=mantissa*2**(d.getUint16(p+8)-16383-31);
      }
      if(tag(i)===0x53534e44 && size>=8){ // SSND
        const skip=d.getUint32(p);
        offset=p+8+skip;bytes=size-8-skip;
      }
      i=p+size+(size%2);
    }
    if(![1,2].includes(channels)||!Number.isInteger(rate)||rate<32000||rate>96000||
       ![16,24,32].includes(bits)||!frames||offset===undefined||bytes<frames*channels*bits/8)
      throw Error('32〜96 kHzのモノ／ステレオAIFF（非圧縮PCM 16/24/32 bit）を選んでください。');
    if(frames<rate/2||frames>30e6)throw Error('0.5秒以上、3,000万サンプル以内のAIFFを選んでください。');
    return {channels,rate,frames,code:1,bits,offset,little:false};
  }

  function readPcm(buffer,info){
    const d=new DataView(buffer);
    const {channels,rate,frames,code,bits,offset,little}=info;
    const ch = Array.from({length:channels},()=>new Float32Array(frames));
    let pos=offset;
    for(let i=0;i<frames;i++) for(let c=0;c<channels;c++,pos+=bits/8) {
      let v;
      if (code === 3) v=d.getFloat32(pos,little);
      else if (bits === 16) v=d.getInt16(pos,little)/32768;
      else if (bits === 24){
        const signed=d.getInt8(pos+(little?2:0)),low=d.getUint8(pos+(little?0:2));
        v=(signed*65536+d.getUint8(pos+1)*256+low)/8388608;
      }else v=d.getInt32(pos,little)/2147483648;
      if (!Number.isFinite(v) || Math.abs(v)>8) throw Error('音源に不正なサンプルが含まれます。');
      ch[c][i]=v;
    }
    return {ch,rate};
  }
  function readWav(buffer){return readPcm(buffer,wavInfo(buffer));}

  function wav24(ch,rate) {
    const frames=ch[0].length, stride=ch.length*3;
    const buf=new ArrayBuffer(44+frames*stride+(frames*stride%2)), d=new DataView(buf);
    function tag(p,s){for(let i=0;i<s.length;i++)d.setUint8(p+i,s.charCodeAt(i));}
    tag(0,'RIFF');d.setUint32(4,buf.byteLength-8,true);tag(8,'WAVE');tag(12,'fmt ');
    d.setUint32(16,16,true);d.setUint16(20,1,true);d.setUint16(22,ch.length,true);
    d.setUint32(24,rate,true);d.setUint32(28,rate*stride,true);d.setUint16(32,stride,true);
    d.setUint16(34,24,true);tag(36,'data');d.setUint32(40,frames*stride,true);
    let p=44;
    for(let i=0;i<frames;i++)for(const a of ch){
      const x=limit(Math.round(a[i]*8388608),-8388608,8388607);
      d.setUint8(p++,x);d.setUint8(p++,x>>8);d.setUint8(p++,x>>16);
    }
    return buf;
  }

  function fftPlan(n){
    const rev=new Int32Array(n), cos=new Float64Array(n/2), sin=new Float64Array(n/2);
    for(let i=1;i<n;i++)rev[i]=(rev[i>>1]>>1)|((i&1)*(n>>1));
    for(let i=0;i<n/2;i++){cos[i]=Math.cos(2*Math.PI*i/n);sin[i]=Math.sin(2*Math.PI*i/n);}
    return function transform(re,im,inverse=false){
      for(let i=0;i<n;i++){const j=rev[i];if(j>i){let a=re[i];re[i]=re[j];re[j]=a;a=im[i];im[i]=im[j];im[j]=a;}}
      for(let size=2;size<=n;size*=2){
        const half=size>>1, stride=n/size;
        for(let i=0;i<n;i+=size)for(let j=0;j<half;j++){
          const a=i+j,b=a+half,k=j*stride,s=inverse?sin[k]:-sin[k];
          const x=cos[k]*re[b]-s*im[b],y=s*re[b]+cos[k]*im[b];
          re[b]=re[a]-x;im[b]=im[a]-y;re[a]+=x;im[a]+=y;
        }
      }
      if(inverse)for(let i=0;i<n;i++){re[i]/=n;im[i]/=n;}
    };
  }

  function curveAt(curve,t,times,i) {
    let k=1;
    while(k<times.length-1 && times[k]<t) k++;
    const mix=limit((t-times[k-1])/(times[k]-times[k-1]),0,1);
    return curve[k-1][i]*(1-mix)+curve[k][i]*mix;
  }

  function grainBank(profiles,rate,n,hop,win,transform,bandOf){
    return profiles.grains.map(encoded=>{
      const bytes=Uint8Array.from(atob(encoded),s=>s.charCodeAt(0)),d=new DataView(bytes.buffer);
      const samples=Float32Array.from({length:bytes.length/2},(_,i)=>d.getInt16(i*2,true)/32768);
      const table=[];
      for(let frame=0;frame<=Math.ceil(.36*rate/hop);frame++){
        const re=new Float64Array(n),im=new Float64Array(n),band=new Float64Array(5);
        for(let i=0;i<n;i++){
          const pos=(frame*hop+i-n/2)*profiles.grainRate/rate,idx=Math.floor(pos),f=pos-idx;
          re[i]=((samples[idx]||0)*(1-f)+(samples[idx+1]||0)*f)*win[i];
        }
        transform(re,im);
        for(let k=0;k<bandOf.length;k++){const b=bandOf[k];if(b>=0)band[b]+=re[k]*re[k]+im[k]*im[k];}
        table.push({re,im,band});
      }
      return table;
    });
  }

  // K-weighting: high shelf followed by the RLB high-pass. Accumulate
  // 100 ms blocks for both the phrase envelope and gated level matching.
  function measure(ch,rate,delta){
    const step=Math.round(rate/10), frames=ch[0].length;
    const blocks=new Float64Array(Math.ceil(frames/step));
    const k=Math.tan(Math.PI*1681.97445/rate), q=.70717524;
    const hi=10**(3.99984/20), mid=hi**.49966677, norm=1+k/q+k*k;
    const a1=2*(k*k-1)/norm,a2=(1-k/q+k*k)/norm;
    const b0=(hi+mid*k/q+k*k)/norm,b1=2*(k*k-hi)/norm,b2=(hi-mid*k/q+k*k)/norm;
    const h=Math.tan(Math.PI*38.13547/rate), hq=.50032704, hn=1+h/hq+h*h;
    const r1=2*(h*h-1)/hn,r2=(1-h/hq+h*h)/hn;
    for(let c=0;c<ch.length;c++){
      const src=ch[c], diff=delta?.[c];
      let shelf1=0,shelf2=0,high1=0,high2=0;
      for(let j=0;j<blocks.length;j++){
        const end=Math.min(frames,(j+1)*step);
        let energy=0;
        for(let i=j*step;i<end;i++){
          const x=src[i]+(diff?diff[i]:0);
          const y=b0*x+shelf1;
          shelf1=b1*x-a1*y+shelf2;
          shelf2=b2*x-a2*y;
          const z=y+high1;
          high1=-2*y-r1*z+high2;
          high2=y-r2*z;
          energy+=z*z;
        }
        blocks[j]+=energy/(end-j*step);
      }
    }
    const windows=[];
    for(let j=3;(j+1)*step<=frames;j++){
      const energy=(blocks[j-3]+blocks[j-2]+blocks[j-1]+blocks[j])/4;
      if(energy>1.173e-7)windows.push(energy);
    }
    const mean=values=>values.reduce((s,v)=>s+v,0)/Math.max(1,values.length);
    const floor=mean(windows)*.1;
    return {step,blocks,level:mean(windows.filter(x=>x>=floor))};
  }

  function interpolate(values,index){
    const pos=limit(index,0,values.length-1),j=Math.floor(pos);
    return values[j]+(values[Math.min(j+1,values.length-1)]-values[j])*(pos-j);
  }

  function mixPlan(track,n,hop,style){
    const {ch,rate}=track, live=style==='live', dt=hop/rate;
    const {blocks,step,level}=measure(ch,rate);
    // A symmetric window follows loud and quiet phrases without moving
    // attack times or pumping on individual drum hits.
    const phrase=blocks.map((_,i)=>{
      let energy=0,weight=0;
      for(let j=Math.max(0,i-12);j<Math.min(blocks.length,i+13);j++){
        const w=13-Math.abs(j-i);
        energy+=blocks[j]*w;weight+=w;
      }
      return limit(ratioDb(energy/weight,level)*(live?.48:.26),live?-2.7:-1.6,1.8);
    });
    const anchors=[65,185,410,1100,2900,5700,10500];
    const body=live?[-1.4,.9,.45,0,-.6,-1.8,-2.7]:[.35,.2,-1.3,-.05,.45,-.85,-1.55];
    const punch=live?[2.6,3.2,2.6,1.35,1.7,2.4,2.1]:[3.8,3.4,2.2,1.45,2.1,2.4,1.7];
    const width=live?[-2.4,-.7,.1,.25,-.8,-1.9,-2.6]:[-3.5,-.8,.5,1.2,.65,-.7,-1.3];
    const bands=anchors.length, bins=n/2+1;
    const lower=new Uint8Array(bins), blend=new Float64Array(bins);
    for(let k=0;k<bins;k++){
      const hz=Math.max(1,k*rate/n);
      let j=0;
      while(j<bands-2 && hz>anchors[j+1])j++;
      lower[k]=j;
      blend[k]=limit(Math.log(hz/anchors[j])/Math.log(anchors[j+1]/anchors[j]),0,1);
    }
    const energy=new Float64Array(bands),memory=new Float64Array(bands);
    const attack=new Float64Array(bands),direct=new Float64Array(bands),side=new Float64Array(bands);
    const follow=1-Math.exp(-dt/.095);
    const release=anchors.map(hz=>Math.exp(-dt/(hz<250?.065:.035)));
    const roomSend=live?new Float32Array(Math.ceil((ch[0].length+n/2)/hop)):null;

    function shape(center,power,re,im,cuts,addRe,addIm){
      energy.fill(0);
      for(let k=1;k<bins;k++){
        const j=lower[k],u=blend[k];
        energy[j]+=power[k]*(1-u);
        energy[j+1]+=power[k]*u;
      }
      const phraseDb=interpolate(phrase,center/step-.5);
      for(let j=0;j<bands;j++){
        // Compare each band with its recent energy. A track-relative
        // floor keeps faint hiss from triggering a full-strength accent.
        const floor=Math.max(1e-10,n*n*level*(j<4?.0003:.000015));
        const rise=ratioDb(energy[j]+floor,memory[j]+floor);
        const target=limit((rise-1)/7,0,1);
        attack[j]=Math.max(target,attack[j]*release[j]);
        memory[j]+=follow*(energy[j]-memory[j]);
        const db=phraseDb+body[j]+punch[j]*(attack[j]-.13);
        direct[j]=10**(db/20);
        // Pull in diffuse treble between attacks, retaining the stereo
        // image of the hit itself. Low-end narrowing is independent.
        const spread=width[j]*(j>=5?1-.75*attack[j]:1);
        side[j]=direct[j]*(10**(spread/20)-1);
      }
      if(roomSend)roomSend[center/hop]=.56+.8*Math.max(attack[1],attack[2],attack[4]);
      for(let k=0;k<bins;k++){
        const j=lower[k],u=blend[k];
        const gain=direct[j]*(1-u)+direct[j+1]*u;
        const extra=(side[j]*(1-u)+side[j+1]*u)*.5;
        const sr=ch.length===2?(re[0][k]-re[1][k])*extra:0;
        const si=ch.length===2?(im[0][k]-im[1][k])*extra:0;
        const gr=1+cuts[k]+addRe[k],gi=addIm[k];
        for(let c=0;c<ch.length;c++){
          const x=re[c][k]*gain+(c?-sr:sr),y=im[c][k]*gain+(c?-si:si);
          re[c][k]=x*gr-y*gi-re[c][k];
          im[c][k]=y*gr+x*gi-im[c][k];
          if(k>0 && k<n/2){
            re[c][n-k]=re[c][k];
            im[c][n-k]=-im[c][k];
          }
        }
      }
    }
    return {shape,roomSend,level};
  }

  // A filtered send into two sparse early-reflection patterns. Use a
  // circular buffer so the room does not require another track-sized copy.
  function addRoom(ch,delta,rate,hop,send){
    const ring=new Float32Array(16384),mask=ring.length-1;
    const delays=[[13.1,19.7,27.9,33.1,42.3,54.9,68.7,89.3],
                  [15.7,22.3,25.7,36.9,45.1,58.7,74.3,84.9]]
                  .map(row=>row.map(ms=>Math.round(rate*ms/1000)));
    const weights=[.104,-.095,.086,.078,-.067,.057,-.046,-.039];
    const lo=1-Math.exp(-2*Math.PI*180/rate),hi=1-Math.exp(-2*Math.PI*4600/rate);
    let bass=0,air=0;
    const frames=ch[0].length;
    for(let i=0;i<frames;i++){
      let mid=0;
      for(let c=0;c<ch.length;c++)mid+=ch[c][i]+delta[c][i];
      mid/=ch.length;
      bass+=lo*(mid-bass);
      air+=hi*(mid-bass-air);
      ring[i&mask]=air*interpolate(send,i/hop);
      const edge=Math.min(1,(frames-i-1)/(.025*rate));
      for(let c=0;c<ch.length;c++){
        let room=0;
        for(let j=0;j<weights.length;j++)room+=ring[(i-delays[c][j])&mask]*weights[j];
        delta[c][i]+=room*edge;
      }
    }
  }

  // Track local spectral peaks over time. Both channels receive the same real
  // gain. No room, replacement samples or broadband EQ enter this signal path.
  function resonancePlan(rate,n,hop,range,bucketCount,bucketSec){
    const band={wide:[5000,15000],lower:[5000,9000],upper:[9000,15000]}[range];
    if(!Array.isArray(band))throw Error('対象帯域を選び直してください。');
    const hz=rate/n,dt=hop/rate;
    const first=Math.ceil(band[0]/hz),last=Math.floor(band[1]/hz);
    const bins=n/2+1,margin=Math.max(5,Math.round(260/hz));
    const prefix=new Float64Array(bins+1),target=new Float64Array(bins);
    let prior=new Float32Array(bins),age=new Float32Array(bins);
    const reduction=new Float64Array(bins);
    const floor=n*n*2e-9, rise=1-Math.exp(-dt/.023),release=1-Math.exp(-dt/.036);
    // Accumulate removed spectral power in 250 Hz bands for audition markers.
    const groupHz=250,groups=1+Math.floor((band[1]-band[0])/groupHz);
    const history=new Float64Array(bucketCount*groups);
    let sinceHit=0,activeFrames=0,maxDb=0;
    function shape(power,strike,center,gain){
      sinceHit=strike?0:sinceHit+dt;
      for(let k=0;k<bins;k++)prefix[k+1]=prefix[k]+power[k];
      target.fill(0);age.fill(0);
      for(let k=first;k<=last;k++){
        const p=power[k];
        if(p<floor||p<power[k-1]||p<=power[k+1])continue;
        const lo=Math.max(0,k-margin),hi=Math.min(bins-1,k+margin);
        const surround=(prefix[k-2]-prefix[lo]+prefix[hi+1]-prefix[k+3])/(hi-lo-4);
        if(p<6*(surround+floor))continue;
        age[k]=Math.min(.15,dt+Math.max(prior[k-1],prior[k],prior[k+1]));
        if(age[k]<.045||sinceHit<.035)continue;
        const depth=limit((ratioDb(p,surround+floor)-7)*.45,0,6)*
          limit((age[k]-.045)/.055,0,1)*limit((sinceHit-.035)/.045,0,1);
        for(let j=Math.max(first,k-2);j<=Math.min(last,k+2);j++){
          const distance=Math.abs(j-k);
          target[j]=Math.max(target[j],depth*(distance===0?1:distance===1?.85:.30));
        }
      }
      [prior,age]=[age,prior];
      let frameDb=0;
      const bucket=Math.min(bucketCount-1,Math.floor(center/rate/bucketSec));
      for(let k=first;k<=last;k++){
        // Back off immediately on an attack; ease the cut back in afterwards.
        const db=sinceHit<.035?0:reduction[k]+(target[k]-reduction[k])*(target[k]>reduction[k]?rise:release);
        reduction[k]=db<.025?0:db;
        if(!reduction[k])continue;
        gain[k]=10**(-db/20)-1;
        frameDb=Math.max(frameDb,db);
        const group=Math.floor((k*hz-band[0])/groupHz);
        history[bucket*groups+group]+=power[k]*gain[k]*gain[k];
      }
      if(frameDb>0)activeFrames++;
      maxDb=Math.max(maxDb,frameDb);
      return frameDb>0;
    }
    function annotate(regions){
      for(const region of regions){
        const totals=new Float64Array(groups);
        for(let i=Math.floor(region.start/bucketSec);i<Math.min(bucketCount,Math.ceil(region.end/bucketSec));i++)
          for(let j=0;j<groups;j++)totals[j]+=history[i*groups+j];
        const energy=Math.max(...totals);
        if(energy>0)region.focusHz=Math.min(band[1],band[0]+(totals.indexOf(energy)+.5)*groupHz);
      }
      return {range,activeFrames,maxDb};
    }
    return {shape,annotate};
  }

  function process(track,voice,profiles,progress=()=>{},useRecording=true,style='decay',range='wide'){
    const {ch,rate}=track, frames=ch[0].length, channels=ch.length;
    if(!['decay','dtm','live','resonance'].includes(style))throw Error('仕上がりを選び直してください。');
    if(voice && (voice.rate!==rate || voice.ch.length!==channels || voice.ch[0].length!==frames))
      throw Error('伴奏と歌声は、開始位置・長さ・サンプルレート・チャンネル数を揃えて書き出してください。');
    const n=2**Math.round(Math.log2(rate*.043)), hop=n/4, bins=n/2+1, dt=hop/rate;
    const mix=style==='live'||style==='dtm'?mixPlan(track,n,hop,style):null;
    const win=Float64Array.from({length:n},(_,i)=>.5-.5*Math.cos(2*Math.PI*i/n));
    const transform=fftPlan(n), array=len=>new Float64Array(len);
    const re=ch.map(()=>array(n)),im=ch.map(()=>array(n)),delta=ch.map(()=>new Float32Array(frames));
    const power=array(bins), previous=array(bins), cuts=array(bins), previousCuts=array(bins),hatCuts=array(bins);
    const bandOf=Int8Array.from({length:bins},(_,k)=>profiles.edges.findIndex((lo,j)=>k*rate/n>=lo&&k*rate/n<profiles.edges[j+1]));
    const bank=useRecording&&style!=='resonance'?grainBank(profiles,rate,n,hop,win,transform,bandOf):null;
    const addRe=array(bins),addIm=array(bins);
    let hitNumber=0,grainFrames=0;
    const bandenergy=array(5), hatAnchor=array(5);
    const notes=Array.from({length:42},(_,i)=>{
      const midi=i+43, f=440*2**((midi-69)/12);
      const partials=Array.from({length:12},(_,j)=>Math.round((j+1)*f*n/rate));
      const profile=profiles.piano.reduce((a,b)=>Math.abs(midi-a.note)<Math.abs(midi-b.note)?a:b);
      return {midi,partials,profile:profile.curve};
    });
    const tonalAnchor=array(3), tone=array(3);
    let hatAge=10, pitchAge=0, stable=-1, pitchAnchor=false, lastTone=0,lastHat=0;
    let hatFrames=0,toneFrames=0,highest=0;
    const bucketSec=.25, buckets=new Float64Array(Math.ceil(frames/rate/bucketSec));
    const referenceEnergy=new Float64Array(buckets.length);
    const resonance=style==='resonance'?resonancePlan(rate,n,hop,range,buckets.length,bucketSec):null;
    function shapeDecay(center,highPower,peak,strike){
      hatAge+=dt;
      if(strike && hatAge>.048){hatAge=0;hitNumber++;lastHat=highPower;hatAnchor.set(bandenergy);}
      if(hatAge<.035 && highPower>=lastHat){lastHat=highPower;hatAnchor.set(bandenergy);}
      let hatMax=0;
      if(hatAge>.046 && hatAge<.35 && highPower>n*n*.000002 && bandenergy[0]>hatAnchor[0]*.025){
        const gains=array(5);
        for(let b=1;b<5;b++){
          const change=ratioDb(bandenergy[b],hatAnchor[b])-ratioDb(bandenergy[0],hatAnchor[0]);
          const expected=curveAt(profiles.hats,hatAge,profiles.times,b);
          gains[b]=limit((change-expected-2.0)*.75,0,7)*limit((hatAge-.04)/.025,0,1)*limit((.35-hatAge)/.05,0,1);
          hatMax=Math.max(hatMax,gains[b]);
        }
        // Smooth across neighboring frequency bands to avoid sharp edges in the gain curve.
        const centers=profiles.edges.slice(0,-1).map((e,i)=>Math.sqrt(e*profiles.edges[i+1]));
        for(let k=Math.ceil(3000*n/rate);k<bins;k++){
          const hz=k*rate/n;if(hz>profiles.edges[5])break;
          let b=1;while(b<4&&hz>centers[b])b++;
          const u=limit((hz-centers[b-1])/(centers[b]-centers[b-1]),0,1);
          cuts[k]=(gains[b-1]*(1-u)+gains[b]*u)*limit((profiles.edges[5]-hz)/1600,0,1);
        }
      }
      hatCuts.set(cuts);
      // A stable, prominent harmonic series is required before shaping any overtone.
      let best=-1,score=0;
      for(let i=0;i<notes.length;i++){
        let support=0,strength=0;
        for(let j=0;j<4;j++){
          const k=notes[i].partials[j],p=power[k],side=(power[Math.max(1,k-2)]+power[k+2])*.5;
          if(p>side*1.65 && p>peak*.002)support++;
          strength+=Math.max(0,p-side*.85)/(1+j);
        }
        if(support>=3 && strength>score){score=strength;best=i;}
      }
      if(best!==stable){stable=best;pitchAge=0;pitchAnchor=false;lastTone=0;}
      pitchAge+=dt;
      let toneMax=0;
      if(stable>=0 && score>n*n*.000015){
        const note=notes[stable];tone.fill(0);
        for(let j=0;j<12;j++){
          const k=note.partials[j], g=j<3?0:j<6?1:2;
          tone[g]+=power[k-1]+power[k]+power[k+1];
        }
        if(tone[0]>lastTone*2.4 && lastTone>0){pitchAge=dt;pitchAnchor=false;}
        lastTone=tone[0];
        if(pitchAge<=.045 || !pitchAnchor){tonalAnchor.set(tone);pitchAnchor=true;}
        if(pitchAge>.065 && pitchAge<.36 && tone[0]>tonalAnchor[0]*.04){
          for(let g=1;g<3;g++){
            const relative=ratioDb(tone[g],tonalAnchor[g])-ratioDb(tone[0],tonalAnchor[0]);
            const cut=limit((relative-curveAt(note.profile,pitchAge,profiles.times,g)-2.5)*.65,0,5)
                *limit((.36-pitchAge)/.05,0,1);
            for(let j=g===1?3:6;j<(g===1?6:12);j++){
              const k=note.partials[j];
              if(k*rate/n<1000)continue;
              for(let d=-1;d<=1;d++)cuts[k+d]=Math.max(cuts[k+d],cut*(d===0?1:.65));
              toneMax=Math.max(toneMax,cut);
            }
          }
        }
      }
      let active=false;
      for(let k=0;k<bins;k++){
        // On a complete mix, favor the stereo sides; a centered voice shares bands with instruments.
        let protect=1;
        if(!voice){
          if(channels===2){
            const side=(re[0][k]-re[1][k])**2+(im[0][k]-im[1][k])**2;
            protect=.30+.70*limit(side/(4*power[k]+1e-10),0,1);
          }else protect=.40;
        }
        const target=cuts[k]*protect, prev=previousCuts[k];
        const db=strike?0:(target>prev?.72*target+.28*prev:.43*target+.57*prev);
        previousCuts[k]=db<.025?0:db;cuts[k]=previousCuts[k];if(cuts[k]>0)active=true;
        highest=Math.max(highest,cuts[k]);
      }
      if(hatMax>.1&&!strike)hatFrames++;
      if(toneMax>.1&&!strike)toneFrames++;
      if(active||mix){
        if(active)for(let k=0;k<bins;k++)cuts[k]=10**(-cuts[k]/20)-1;
        addRe.fill(0);addIm.fill(0);
        if(active && bank && hatMax>.1 && hatAge>.046 && hatAge<.35){
          const source=bank[hitNumber%bank.length][Math.round(hatAge/dt)];
          for(let k=0;k<bins;k++){
            const b=bandOf[k];if(b<1 || cuts[k]>=0 || hatCuts[k]<.1)continue;
            const rr=source.re[k],ri=source.im[k],recorded=Math.hypot(rr,ri);
            if(source.band[b]<1e-8||recorded<1e-8)continue;
            // The recording supplies the phase and fine texture of the new tail.
            // Keep the current hit's level and inter-channel phase relation.
            let ar=re[0][k],ai=im[0][k];
            if(channels===2 && ar*ar+ai*ai < power[k]*.10){ar=re[1][k];ai=im[1][k];}
            const anchor=Math.hypot(ar,ai);if(anchor<1e-7)continue;
            const relative=recorded*Math.sqrt(bandenergy[b]/(source.band[b]*(power[k]+1e-12)));
            const budget=Math.min(-cuts[k],1-10**(-hatCuts[k]/20));
            const amount=budget*.70*Math.min(1,relative)/(recorded*anchor);
            addRe[k]=(rr*ar+ri*ai)*amount;addIm[k]=(ri*ar-rr*ai)*amount;
          }
          grainFrames++;
        }
        if(mix)mix.shape(center,power,re,im,cuts,addRe,addIm);
      }
      return active||Boolean(mix);
    }
    for(let center=0,index=0;center<frames+n/2;center+=hop,index++){
      const begin=center-n/2;
      for(let c=0;c<channels;c++){
        const r=re[c],m=im[c],src=ch[c];m.fill(0);
        for(let i=0;i<n;i++)r[i]=(src[begin+i]||0)*win[i];
        transform(r,m);
      }
      bandenergy.fill(0);cuts.fill(0);
      let flux=0,oldHi=0,hi=0,peak=0;
      for(let k=0;k<bins;k++){
        let p=0;for(let c=0;c<channels;c++)p+=re[c][k]**2+im[c][k]**2;
        p/=channels;power[k]=p;peak=Math.max(peak,p);
        const b=bandOf[k];
        if(b>=0){bandenergy[b]+=p;if(b>=1){const mag=Math.sqrt(p);flux+=Math.max(0,mag-previous[k]);oldHi+=previous[k];hi+=mag;previous[k]=mag;}}
      }
      const highPower=bandenergy[1]+bandenergy[2]+bandenergy[3]+bandenergy[4];
      const strike=highPower>n*n*.000015 && flux>.21*(oldHi+1e-4) && hi>oldHi*1.10;
      const changed=resonance?resonance.shape(power,strike,center,cuts):shapeDecay(center,highPower,peak,strike);
      if(changed){
        for(let c=0;c<channels;c++){
          const r=re[c],m=im[c];
          if(!mix)for(let k=0;k<n;k++){
            const j=k<bins?k:n-k,gr=cuts[j]+addRe[j],gi=k<bins?addIm[j]:-addIm[j];
            const real=r[k];r[k]=real*gr-m[k]*gi;m[k]=m[k]*gr+real*gi;
          }
          transform(r,m,true);
          for(let i=Math.max(0,-begin);i<Math.min(n,frames-begin);i++)delta[c][begin+i]+=r[i]*win[i]/1.5;
        }
      }
      if(index%64===0 && center<frames)progress(center/frames);
    }
    progress(1);
    if(mix?.roomSend)addRoom(ch,delta,rate,hop,mix.roomSend);
    let match=1;
    if(mix && mix.level>0){
      const wetLevel=measure(ch,rate,delta).level;
      if(wetLevel>0)match=limit(Math.sqrt(mix.level/wetLevel),.5,2);
    }
    const dry=ch;
    let max=0,dryPeak=0,signal=0,error=0;
    for(let c=0;c<channels;c++)for(let i=0;i<frames;i++){
      if(mix){
        delta[c][i]=match*delta[c][i]+(match-1)*dry[c][i];
      }
      if(voice)dry[c][i]+=voice.ch[c][i];
      const s=dry[c][i],e=delta[c][i];max=Math.max(max,Math.abs(s),Math.abs(s+e));signal+=s*s;error+=e*e;
      const bucket=Math.floor(i/(rate*bucketSec));
      buckets[bucket]+=e*e;
      referenceEnergy[bucket]+=s*s;
      dryPeak=Math.max(dryPeak,Math.abs(s));
    }
    const trim=max>1-1/8388608?0.999/max:1;
    // Keep headroom at sample peaks, or respect the original peak when it
    // already exceeds the target. Work before the shared audition gain.
    const ceiling=Math.max(10**(-1.5/20)/trim,dryPeak);
    let fraction=1;
    if(max>ceiling){
      for(let c=0;c<channels;c++)for(let i=0;i<frames;i++){
        const x=dry[c][i], d=delta[c][i], wet=x+d;
        if(wet>ceiling)fraction=Math.min(fraction,(ceiling-x)/d);
        else if(wet< -ceiling)fraction=Math.min(fraction,(-ceiling-x)/d);
      }
    }
    const recommended=Math.floor(limit(fraction,0,1)*100);
    const duration=frames/rate;
    const windowBins=Math.min(12,buckets.length), ranked=[],regions=[];
    let change=0,reference=0;
    const floor=Math.max(1e-10,.10*signal/buckets.length*windowBins);
    for(let i=0;i<buckets.length;i++){
      change+=buckets[i];reference+=referenceEnergy[i];
      if(i>=windowBins){change-=buckets[i-windowBins];reference-=referenceEnergy[i-windowBins];}
      if(i+1<windowBins || change<=1e-10)continue;
      const start=(i+1-windowBins)*bucketSec;
      ranked.push({start,end:Math.min(duration,start+3),score:change/(Math.max(0,reference)+floor)});
    }
    ranked.sort((a,b)=>b.score-a.score);
    for(const gap of [Math.max(.15,duration*.05),.15]){
      for(const {start,end} of ranked){
        if(regions.length===5)break;
        if(regions.every(r=>r.end+gap<=start || end+gap<=r.start))regions.push({start,end});
      }
    }
    const focus=resonance?.annotate(regions);
    return {dry,delta,rate,trim,regions,stats:{style,match,recommended,seconds:frames/rate,hatFrames,toneFrames,grainFrames,highestCutDb:focus?.maxDb??highest,...(focus?{focus}:{}),
            differenceDb: error>0?ratioDb(error,signal):null,stepSeconds:dt}};
  }

  function regionFrames(r,rate,frames){
    return [Math.max(0,Math.floor(r.start*rate)),Math.min(frames,Math.ceil(r.end*rate))];
  }
  // Compose overlapping restorations by retaining the strongest restoration
  // at each frame. Use this same envelope for playback and file export.
  function editMask(kept,rate,frames,start,end){
    const mask=new Float32Array(end-start).fill(1);
    for(const r of kept){
      const [a,b]=regionFrames(r,rate,frames);
      const fade=Math.max(1,Math.min(Math.round(rate*.025),Math.floor((b-a-1)/2)));
      for(let i=Math.max(start,a);i<Math.min(end,b);i++){
        const weight=1-Math.min(1,(i-a)/fade,(b-1-i)/fade);
        mask[i-start]=Math.min(mask[i-start],weight);
      }
    }
    return mask;
  }
  function render(result,amount=1,kept=[],region=null){
    const {dry,delta,rate,trim}=result;
    const frames=dry[0].length;
    const [start,end]=region?regionFrames(region,rate,frames):[0,frames];
    const mask=kept.length?editMask(kept,rate,frames,start,end):null;
    return dry.map((channel,c)=>{
      const wet=new Float32Array(end-start);
      for(let j=0;j<wet.length;j++){
        const i=start+j;
        wet[j]=(channel[i]+amount*(mask?mask[j]:1)*delta[c][i])*trim;
      }
      return wet;
    });
  }
  return {readWav,wavInfo,aiffInfo,readPcm,wav24,process,render,regionFrames,editMask};
})();
if(typeof module!=='undefined' && module.exports)module.exports=Yoin;
