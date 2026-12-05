const $ = id => document.getElementById(id);
const state={stems:false,worker:null,result:null,ctx:null,nodes:null,pos:0,began:0,mode:'wet',keep:new Set(),token:0,fileName:'',peaks:[],changes:[],loop:null};
const files={base:null,voice:null};
const fileSlots=Array.from(document.querySelectorAll('.drop[data-slot]'));
const creators=$('creatorLinks');
const narrowRail=matchMedia('(max-width:840px)');
function syncCreatorLinks(){creators.open=!narrowRail.matches||location.hash==='#creatorLinks';}
syncCreatorLinks();
narrowRail.addEventListener('change',syncCreatorLinks);
window.addEventListener('hashchange',()=>{if(location.hash==='#creatorLinks')creators.open=true;});
document.querySelector('.brand .by').onclick=()=>{creators.open=true;creators.querySelector('summary').focus();};
document.addEventListener('pointerdown',event=>{
  if(narrowRail.matches&&creators.open&&!creators.contains(event.target))creators.open=false;
});
document.addEventListener('keydown',event=>{
  if(event.key==='Escape'&&narrowRail.matches&&creators.open){creators.open=false;creators.querySelector('summary').focus();}
});
const styles=Array.from(document.querySelectorAll('[data-style]'));
state.style='live';
let trial=null,playbackRequest=0;
const choices=[];
const seconds=t=>Math.floor(t/60)+':'+String(Math.floor(t)%60).padStart(2,'0');
function message(s,bad=false){writeCopy('status',s);$('status').className=bad?'error':'';}
function length(){return state.result?.stats.seconds||0;}
function position(){
  const pos=state.nodes?state.pos+Math.max(0,state.ctx.currentTime-state.began):state.pos;
  if(state.loop&&pos>=state.loop.end)return state.loop.start+(pos-state.loop.start)%(state.loop.end-state.loop.start);
  return Math.min(length(),pos);
}
function stop(reset=false){
  playbackRequest++;
  state.pos=reset?0:position();
  if(state.nodes){for(const s of state.nodes.sources){s.onended=null;try{s.stop();}catch{}s.disconnect();}for(const g of state.nodes.gains)g.disconnect();state.nodes=null;}
  writeCopy('play','▶ 再生');
}
function enable(on){
  $('save').disabled=!on;
  $('compareOpen').disabled=!on;
  $('diffKey').hidden=!on;
  $('output').hidden=!on;$('play').disabled=!on;$('seek').disabled=!on;
  document.querySelectorAll('.aud').forEach(b=>b.disabled=!on);
  if(!$('historyView').hidden)drawHistory();
}
function clearResult(){
  if($('compareDialog').open)$('compareDialog').close();
  trial=null;
  writeCopy('advice','');
  state.token++;if(state.worker)state.worker.terminate();state.worker=null;stop(true);
  state.job?.controller.abort();
  state.result=null;state.buffers=null;state.peaks=[];state.changes=[];state.loop=null;$('unloop').hidden=true;state.keep.clear();enable(false);
  state.job=null;
  $('activity').hidden=true;
  delete $('activity').dataset.stage;
  message('');
  $('name').textContent=DEMO.title;
  $('trackCredit').hidden=false;
  $('demo').hidden=false;
  writeCopy('sessionInfo','MP3・WAVなどを読み込んで、仕上がりを聴き比べます。');
  $('saveExcerpt').hidden=true;
  $('name').title='';
  writeCopy('details','出力形式　24 bit WAV');
  state.mode='wet';
  document.querySelectorAll('.aud').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode==='wet')));
  paint();
}
function resetSlots(stems){
  clearHistory();
  for(const slot of Object.keys(files)){
    files[slot]=null;$(slot+'File').value='';
    writeCopy(slot+'Name',stems?'ファイルを選択':'MP3・WAVなどを選択');
    $(slot+'File').title='';
  }
  highlightDrop(null);
  writeCopy('baseLabel',stems?'伴奏ファイル':'音楽ファイルをドロップ');
}
function setMode(stems){
  if(state.stems===stems)return;
  clearResult();state.stems=stems;$('voiceBox').hidden=!stems;
  resetSlots(stems);
  $('one').setAttribute('aria-pressed',String(!stems));$('two').setAttribute('aria-pressed',String(stems));
  writeCopy('modeHelp',stems?'伴奏と歌声をそれぞれの枠にドロップしてください。効果は伴奏にかかります。':'読み込むと、歌声を含む曲全体を自動で解析します。');
}
let cachedDemo=null;
async function loadDemo(signal){
  if(cachedDemo)return cachedDemo;
  const embedded=$('demoBytes');
  let bytes;
  if(embedded)bytes=Uint8Array.from(atob(embedded.textContent),char=>char.charCodeAt(0));
  else{
    const response=await fetch('media/'+DEMO.file,{signal});
    if(!response.ok)throw Error('デモ曲を取得できませんでした。もう一度お試しください。');
    bytes=await response.blob();
  }
  signal.throwIfAborted();
  cachedDemo=new File([bytes],DEMO.title+'.mp3',{type:'audio/mpeg'});
  return cachedDemo;
}
// This function runs in the worker with the bundled DSP engine.
function workerAnalyze({data}){
  try{
    const unpack=input=>input.pcm?Yoin.readPcm(input.buffer,input.pcm):input;
    const track=unpack(data.inputs[0]);
    const voice=data.inputs[1]?unpack(data.inputs[1]):null;
    const duration=track.ch[0].length/track.rate;
    const notify=fraction=>postMessage({fraction,duration});
    const r=Yoin.process(track,voice,data.profiles,notify,data.recording,data.style,data.range);
    postMessage({r},[...r.dry,...r.delta].map(a=>a.buffer));
  }catch(err){postMessage({err:err.message});}
}
function setPhase(stage,label){
  $('activity').dataset.stage=stage;
  writeCopy('phase',label);
  $('cancel').hidden=stage==='done';
  writeCopy('estimate','');
  $('analysisPercent').textContent='';
  $('progress').removeAttribute('value');
  $('progress').hidden=stage==='done';
}
function updateClock(){
  const job=state.job;
  if(!job)return;
  const now=performance.now();
  writeCopy('elapsed','経過 {0}',seconds((now-job.started)/1000));
  if($('activity').dataset.stage!=='analyzing')return;
  if(now-job.updated>5000){
    writeCopy('estimate','進捗の更新待ち');
    return;
  }
  const measured=(job.updated-job.analysisStart)/1000;
  if(measured>=1.5 && job.fraction>=.04){
    const remaining=Math.ceil(measured*(1-job.fraction)/job.fraction);
    writeCopy('estimate','解析の残り 約{0}秒',remaining);
  }else writeCopy('estimate','');
}
function beginProgress(demo){
  state.job={started:performance.now(),controller:new AbortController()};
  writeCopy('analysisTime','');
  setPhase('loading',demo?'デモ音源を準備中':'音源を読み込み中');
  updateClock();
  $('activity').hidden=false;
  $('activity').scrollIntoView({block:'nearest'});
}
function showProgress(fraction,duration){
  const job=state.job;
  job.updated=performance.now();
  job.fraction=fraction;
  if(fraction===1){
    setPhase('preparing',['decay','resonance'].includes(state.style)?'試聴データを準備中':'音量合わせ・試聴準備中');
    writeCopy('analysisTime','全曲 {0} を解析済み',seconds(duration));
    return;
  }
  if(job.analysisStart===undefined){
    job.analysisStart=job.updated;
    setPhase('analyzing','解析中');
  }
  writeCopy('analysisTime','解析済み {0} / {1}',seconds(duration*fraction),seconds(duration));
  $('analysisPercent').textContent=Math.floor(fraction*100)+'%';
  $('progress').value=fraction*100;
}
function finishProgress(){
  setPhase('done','解析完了');
  updateClock();
  state.job=null;
  $('analysisPercent').textContent='100%';
  $('progress').value=100;
  writeCopy('analysisTime','試聴・WAV保存ができます。');
}
// Read duration without expanding a compressed track into a large PCM buffer.
async function mediaDuration(file,signal){
  signal.throwIfAborted();
  const media=document.createElement('audio'),url=URL.createObjectURL(file);
  let onAbort,timer;
  try{
    return await new Promise((resolve,reject)=>{
      onAbort=()=>reject(signal.reason);
      signal.addEventListener('abort',onAbort,{once:true});
      media.preload='metadata';
      media.onloadedmetadata=()=>resolve(media.duration);
      // Some streams omit duration. Validate the decoded length again below.
      media.onerror=()=>resolve(null);
      timer=setTimeout(()=>resolve(null),4000);
      media.src=url;
    });
  }finally{
    clearTimeout(timer);signal.removeEventListener('abort',onAbort);
    media.onloadedmetadata=media.onerror=null;
    media.removeAttribute('src');media.load();URL.revokeObjectURL(url);
  }
}
async function readInputs(fileList,signal){
  const inputs=[],other=[];
  let rate=48000;
  for(const [index,file] of fileList.entries()){
    const header=new Uint8Array(await file.slice(0,12).arrayBuffer());
    signal.throwIfAborted();
    const id=String.fromCharCode(...header.subarray(0,4)),format=String.fromCharCode(...header.subarray(8,12));
    const parse=id==='RIFF'&&format==='WAVE'?Yoin.wavInfo:id==='FORM'&&format==='AIFF'?Yoin.aiffInfo:null;
    if(!parse){other.push(index);continue;}
    const buffer=await file.arrayBuffer();
    signal.throwIfAborted();
    const pcm=parse(buffer);
    rate=pcm.rate;inputs[index]={buffer,pcm};
  }
  if(!other.length)return inputs;
  const decoder=new OfflineAudioContext(1,1,rate);
  for(const index of other){
    const file=fileList[index];
    writeCopy('phase','音源を展開中');
    literalText('analysisTime',file.name);
    const duration=await mediaDuration(file,signal);
    if(Number.isFinite(duration)&&duration*rate>30e6+rate*.1)throw Error('音源が長すぎます。短く分けて読み込んでください。');
    const buffer=await file.arrayBuffer();
    signal.throwIfAborted();
    let audio;
    try{audio=await decoder.decodeAudioData(buffer);}
    catch{throw Object.assign(new Error('decode'),{uiMessage:phrase('「{0}」をこのブラウザーで読み取れません。対応形式の音源か、PCM WAVを選んでください。',file.name)});}
    signal.throwIfAborted();
    if(audio.numberOfChannels>2)throw Error('モノラルまたはステレオの音源を選んでください。');
    if(audio.length<rate/2||audio.length>30e6)throw Error('音源は0.5秒以上、展開後3,000万サンプル以内にしてください。');
    const ch=Array.from({length:audio.numberOfChannels},(_,c)=>audio.getChannelData(c).slice());
    inputs[index]={rate,ch};
  }
  return inputs;
}
async function analyze(demo=false,resume=null){
  clearResult();const token=state.token;
  const base=files.base,v=files.voice;
  if(!demo&&(!base||state.stems&&!v)){
    message(state.stems?(base?'次に歌声ファイルを選んでください。':'次に伴奏ファイルを選んでください。'):'音楽ファイルを選んでください。');
    return;
  }
  try{
    const cap=245*1024*1024;
    if(!demo&&(base.size>cap||state.stems&&v.size>cap))throw Error('1ファイル245 MiBまで読み込めます。');
    state.demo=demo;
    beginProgress(demo);
    state.job.resume=resume;
    const signal=state.job.controller.signal;
    const selected=demo?[await loadDemo(signal)]:(state.stems?[base,v]:[base]);
    signal.throwIfAborted();
    const inputs=await readInputs(selected,signal);
    if(token!==state.token)return;
    const code=$('dsp').textContent+'\nself.onmessage='+workerAnalyze.toString();
    const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'}));
    const worker=new Worker(url);URL.revokeObjectURL(url);state.worker=worker;
    const failed=err=>{if(token!==state.token)return;clearResult();message(phrase('処理に失敗しました。{0}',phrase(err)),true);};
    worker.onerror=worker.onmessageerror=()=>failed('音源を選び直してください。');
    worker.onmessage=({data})=>{
      if(token!==state.token)return;
      if(data.err){failed(data.err);return;}
      if(data.fraction!==undefined){showProgress(data.fraction,data.duration);return;}
      worker.terminate();state.worker=null;
      state.fileName=demo?DEMO.title:base.name.replace(/\.[^.]+$/,'')||base.name;state.result=data.r;
      try{
        ready(demo);
        finishProgress();
        if(resume){
          state.pos=resume.pos;
          if(resume.playing)play();
        }
        paint();
      }catch(err){failed(err.message);}
    };
    const transfers=inputs.flatMap(input=>input.pcm?[input.buffer]:input.ch.map(channel=>channel.buffer));
    worker.postMessage({inputs,profiles:PROFILE,style:state.style,range:$('focusRange').value,recording:$('recording').checked},transfers);
  }catch(err){if(token===state.token){clearResult();message(phrase('読み込みに失敗しました。{0}',err.uiMessage||phrase(err.message)),true);}}
}
function makeBuffer(data,scale){
  const b=state.ctx.createBuffer(data.length,data[0].length,state.result.rate);
  data.forEach((a,c)=>{const channel=b.getChannelData(c);for(let i=0;i<a.length;i++)channel[i]=a[i]*scale;});
  return b;
}
function keptRegions(){return Array.from(state.keep,i=>state.result.regions[i]);}
function editDifference(region,extra=[]){
  const r=state.result,b=state.buffers[1],frames=r.dry[0].length;
  const [a,end]=Yoin.regionFrames(region,r.rate,frames);
  const mask=Yoin.editMask([...keptRegions(),...extra],r.rate,frames,a,end);
  for(let c=0;c<r.dry.length;c++){
    const view=b.getChannelData(c),d=r.delta[c];
    for(let i=a;i<end;i++)view[i]=d[i]*mask[i-a]*r.trim;
  }
}
function levels(){
  if(!state.nodes)return;
  const amt=Number($('amount').value)/100;
  const gains=state.mode==='dry'?[1,0]:state.mode==='wet'?[1,amt]:[0,-amt];
  state.nodes.gains.forEach((g,i)=>g.gain.setTargetAtTime(gains[i],state.ctx.currentTime,.006));
}
async function play(){
  if(!state.result)return;
  const token=state.token,request=++playbackRequest;
  try{await state.ctx.resume();}catch(e){message(e.message,true);return;}
  if(token!==state.token||request!==playbackRequest||state.nodes)return;
  if(state.pos>=length()-.01)state.pos=0;
  const gains=state.buffers.map(()=>state.ctx.createGain()),sources=state.buffers.map((b,i)=>{
    const s=state.ctx.createBufferSource();s.buffer=b;
    if(state.loop){s.loop=true;s.loopStart=state.loop.start;s.loopEnd=state.loop.end;}
    s.connect(gains[i]);gains[i].gain.value=0;gains[i].connect(state.ctx.destination);return s;
  });
  state.nodes={sources,gains};state.began=state.ctx.currentTime+.02;levels();
  sources[0].onended=()=>{if(state.nodes?.sources===sources){stop(true);paint();}};
  for(const source of sources)source.start(state.began,state.pos);
  writeCopy('play','Ⅱ 停止');
}
function seek(t,restart=false,loop=null){const resume=Boolean(state.nodes)||restart;stop();state.loop=loop;$('unloop').hidden=!loop;$('saveExcerpt').hidden=!loop;state.pos=Math.max(0,Math.min(length(),t));paint();if(resume)play();}
function drawRegions(){
  const parent=$('regions');parent.replaceChildren();
  state.result.regions.forEach((r,i)=>{
    const li=document.createElement('li'),button=document.createElement('button'),label=document.createElement('label'),box=document.createElement('input');
    button.textContent=r.custom?t('↻ {0} – {1} 秒',r.start.toFixed(3),r.end.toFixed(3)):'↻ '+seconds(r.start)+' – '+seconds(r.end);
    button.onclick=()=>seek(r.start,true,r);
    box.type='checkbox';box.checked=state.keep.has(i);box.onchange=()=>{const playing=Boolean(state.nodes);stop();if(box.checked)state.keep.add(i);else state.keep.delete(i);editDifference(r);if(playing)play();paint();};
    li.append(button);
    if(r.focusHz){
      const frequency=document.createElement('span'),compare=document.createElement('button');
      frequency.className='regionFocus';
      frequency.textContent=t('差分の中心 約{0} kHz',(r.focusHz/1000).toFixed(1));
      compare.textContent=t('区間を比較');
      compare.onclick=()=>{openComparison(r);prepareComparison();};
      li.append(frequency,compare);
    }
    label.append(box,' '+t('原音を残す'));li.append(label);parent.append(li);
  });
  if(!parent.children.length){const li=document.createElement('li');li.textContent=t('この音源に補正候補はありません。');parent.append(li);}
}
function ready(demo){
  const r=state.result;state.ctx??=new AudioContext();
  applyAmount();
  state.buffers=[makeBuffer(r.dry,r.trim),makeBuffer(r.delta,r.trim)];
  $('name').textContent=state.fileName;
  $('trackCredit').hidden=!demo;
  $('demo').hidden=demo;
  if(demo){literalText('baseName',cachedDemo.name);writeCopy('baseLabel','デモ曲を使用中');}
  $('name').title=$('name').textContent;
  writeCopy('sessionInfo','{0} · {1} kHz · {2} · {3}',seconds(length()),r.rate/1000,
    phrase(r.dry.length===2?'ステレオ':'モノラル'),phrase(state.stems?'歌声を固定':'完成ミックス'));
  $('seek').max=length();$('seek').value=0;
  writeCopy('details','{0} · {1} kHz{2}',phrase('出力形式　24 bit WAV'),r.rate/1000,
    r.trim<1?phrase(' · ピーク保護のため原音と処理音に共通で {0} dB',(20*Math.log10(r.trim)).toFixed(2)):'');
  state.peaks=peaksOf(r.dry);
  state.changes=peaksOf(r.delta);
  drawRegions();enable(true);message('');
}
function peaksOf(channels){
  const frames=channels[0].length, bins=720;
  const peaks=new Float32Array(bins);
  for(const channel of channels){
    for(let i=0;i<bins;i++){
      const end=Math.floor((i+1)*frames/bins);
      let peak=peaks[i];
      for(let j=Math.floor(i*frames/bins);j<end;j++)peak=Math.max(peak,Math.abs(channel[j]));
      peaks[i]=peak;
    }
  }
  return peaks;
}
function paint(){
  const c=$('wave'),w=c.clientWidth,h=c.clientHeight,dpr=window.devicePixelRatio||1;
  if(!w||!h)return;
  if(c.width!==Math.round(w*dpr)||c.height!==Math.round(h*dpr)){
    c.width=Math.round(w*dpr);c.height=Math.round(h*dpr);
  }
  const g=c.getContext('2d');
  g.setTransform(dpr,0,0,dpr,0,0);
  g.clearRect(0,0,w,h);
  const dur=length()||DEMO.duration,pos=Math.max(0,position());
  $('time').textContent=seconds(pos)+' / '+seconds(dur);
  $('seek').value=pos;
  const regions=state.result?.regions||[];
  const skipped=regions.filter((_,i)=>state.keep.has(i));
  for(const r of regions){
    g.fillStyle=skipped.includes(r)?'#292e44':'#323457';
    g.fillRect(r.start/dur*w,0,(r.end-r.start)/dur*w,h);
  }
  const ticks=Math.min(Math.floor(w/68),Math.floor(dur));
  g.font='11px Consolas, monospace';
  for(let i=0;i<ticks;i++){
    const x=Math.round(i*w/ticks);
    g.fillStyle='#30354e';g.fillRect(x,0,1,h);
    g.fillStyle='#a5adc8';g.fillText(seconds(i*dur/ticks),x+6,17);
  }
  const peaks=state.result?state.peaks:DEMO.peaks;
  const scale=(h-34)/2/Math.max(.001,...peaks),axis=(h+20)/2;
  const bars=Math.min(peaks.length,Math.ceil(w/3));
  const amount=Number($('amount').value)/100;
  const color=g.createLinearGradient(0,0,w,0);
  color.addColorStop(0,'#9185ff');color.addColorStop(1,'#c4acff');
  for(let i=0;i<bars;i++){
    const end=Math.floor((i+1)*peaks.length/bars);
    let peak=0,diff=0;
    for(let j=Math.floor(i*peaks.length/bars);j<end;j++){
      peak=Math.max(peak,peaks[j]);
      const t=(j+.5)*dur/peaks.length;
      if(state.result && !skipped.some(r=>t>=r.start && t<=r.end)){
        diff=Math.max(diff,state.changes[j]);
      }
    }
    const x=Math.floor(i*w/bars),barWidth=Math.max(1,Math.floor((i+1)*w/bars)-x-1);
    g.fillStyle=color;
    g.fillRect(x,axis-peak*scale,barWidth,Math.max(1,2*peak*scale));
    const y=Math.min((h-34)/2,diff*amount*scale);
    g.fillStyle='#50e2cd';g.fillRect(x,axis-y,barWidth,2*y);
  }
  if(state.result){
    g.fillStyle='white';
    g.fillRect(Math.min(w-2,pos/dur*w),0,2,h);
  }
}
$('one').onclick=()=>setMode(false);$('two').onclick=()=>setMode(true);
function acceptFile(slot,file,resume=null){
  if(!file)return;
  if($('editorView').hidden)showView('editor');
  clearHistory();
  files[slot]=file;
  if(!state.stems)writeCopy('baseLabel','完成ミックス');
  $(slot+'File').title=file.name;
  literalText(slot+'Name',file.name);
  analyze(false,resume);
}
for(const slot of Object.keys(files)){
  const input=$(slot+'File');
  input.onchange=()=>{
    const file=input.files[0];
    input.value=''; // Allow the same file to be selected again after cancel or error.
    acceptFile(slot,file);
  };
}
function containsFiles(transfer){
  if(!transfer)return false;
  return Array.from(transfer.types).includes('Files') ||
    Array.from(transfer.items).some(item=>item.kind==='file') || transfer.files.length>0;
}
function dropSlot(target){
  if(!state.stems)return 'base';
  return target instanceof Element ? target.closest('.drop[data-slot]')?.dataset.slot : null;
}
function highlightDrop(slot){
  for(const box of fileSlots)box.classList.toggle('drag-over',box.dataset.slot===slot);
}
// A native file input only accepts a drop on its own hit area. Handle the whole
// document before the browser can open a dropped WAV as a media page.
function dragOver(event){
  if(!containsFiles(event.dataTransfer))return;
  if(document.querySelector('.labView:not([hidden])')){
    if(!event.target.closest('input[type=file]'))event.preventDefault();
    return;
  }
  event.preventDefault();
  const slot=dropSlot(event.target);
  event.dataTransfer.dropEffect=slot?'copy':'none';
  highlightDrop(slot);
}
window.addEventListener('dragenter',dragOver,true);
window.addEventListener('dragover',dragOver,true);
window.addEventListener('dragleave',event=>{
  if(!event.relatedTarget)highlightDrop(null);
},true);
window.addEventListener('dragend',()=>highlightDrop(null),true);
window.addEventListener('drop',event=>{
  highlightDrop(null);
  const transfer=event.dataTransfer;
  if(!containsFiles(transfer))return;
  if(document.querySelector('.labView:not([hidden])')){
    if(!event.target.closest('input[type=file]'))event.preventDefault();
    return;
  }
  event.preventDefault();
  const slot=dropSlot(event.target);
  if(!slot){message('伴奏または歌声の枠にドロップしてください。',true);return;}
  if(transfer.files.length!==1){message('音源を1ファイルずつドロップしてください。',true);return;}
  acceptFile(slot,transfer.files[0]);
},true);
$('demo').onclick=()=>{
  if(state.stems)setMode(false);
  else resetSlots(false);
  analyze(true);
};
$('cancel').onclick=()=>{clearResult();message('処理を中止しました。');};
function refreshSound(){
  if(!state.result && !state.job)return;
  const resume=state.job?.resume ?? {pos:position(),playing:Boolean(state.nodes)};
  analyze(state.demo,resume);
}
function remember(){
  try{localStorage.setItem('fadera.settings',JSON.stringify(currentSettings()));}catch{}
}
function currentSettings(){
  return {style:state.style,range:$('focusRange').value,recording:$('recording').checked,auto:$('autoAmount').checked,amount:Number($('amount').value)};
}
function applyAmount(){
  if(state.result){
    const recommended=state.result.stats.recommended;
    writeCopy('advice','この曲の目安　{0}%',recommended);
    if($('autoAmount').checked)$('amount').value=recommended;
  }
  $('pct').textContent=$('amount').value+'%';
}
$('recording').onchange=()=>{remember();refreshSound();};
$('focusRange').onchange=()=>{remember();refreshSound();};
function showStyleControls(){
  $('focusControl').hidden=state.style!=='resonance';
  $('recordingControl').hidden=state.style==='resonance';
}
$('autoAmount').onchange=()=>{applyAmount();remember();levels();paint();};
for(const button of styles){
  button.onclick=()=>{
    if(state.style===button.dataset.style)return;
    state.style=button.dataset.style;
    showStyleControls();
    styles.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
    $('wet').textContent=button.querySelector('strong').textContent;
    remember();
    refreshSound();
  };
}
$('play').onclick=()=>state.nodes?stop():play();$('seek').oninput=e=>seek(+e.target.value);
$('unloop').onclick=()=>seek(position());
$('wave').onclick=e=>{if(state.result)seek(e.offsetX/e.currentTarget.clientWidth*length());};
document.querySelectorAll('.aud').forEach(b=>{b.onclick=()=>{state.mode=b.dataset.mode;document.querySelectorAll('.aud').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));levels();};});
$('amount').oninput=()=>{$('autoAmount').checked=false;applyAmount();remember();levels();paint();};
function saveAudio(region=null){
  if(!state.result)return;
  try{const r=state.result,wet=Yoin.render(r,Number($('amount').value)/100,keptRegions(),region);
    const url=URL.createObjectURL(new Blob([Yoin.wav24(wet,r.rate)],{type:'audio/wav'})),a=document.createElement('a');
    const suffix=region?'-'+region.start.toFixed(3)+'-'+region.end.toFixed(3)+'s':'';
    const band=state.style==='resonance'?'-'+r.stats.focus.range:'';
    a.href=url;a.download=state.fileName+'-fadera-'+state.style+band+suffix+'.wav';a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
  }catch(e){message(e.message,true);}
}
$('save').onclick=()=>saveAudio();
$('saveExcerpt').onclick=()=>{if(state.loop)saveAudio(state.loop);};
window.addEventListener('resize',paint);
setInterval(()=>{
  if(state.nodes)paint();
  if(state.job)updateClock();
},100);
$('help').onclick=()=>$('guide').showModal();
function openComparison(region){
  const r=state.result;
  if(!r)return;
  const target=region || state.loop || {start:Math.min(position(),Math.max(0,length()-3)),end:Math.min(length(),position()+3)};
  stop();
  trial={pos:state.pos,loop:state.loop,mode:state.mode};
  $('trialStart').value=target.start.toFixed(3);
  $('trialEnd').value=(Math.floor(target.end*1000)/1000).toFixed(3);
  $('overallChoice').value='unrecorded';
  $('trialSetup').hidden=false;$('trialListen').hidden=true;
  writeCopy('trialFeedback','');
  $('compareDialog').showModal();
}
function prepareComparison(){
  const start=$('trialStart').valueAsNumber,end=$('trialEnd').valueAsNumber;
  if(!Number.isFinite(start)||!Number.isFinite(end)||start<0||end>length()||end-start<.001-1e-9){
    writeCopy('trialFeedback','曲の範囲内で、開始から1ミリ秒以上後の終了時刻を指定してください。');return;
  }
  const region={start,end},r=state.result;
  const [a,b]=Yoin.regionFrames(region,r.rate,r.dry[0].length);
  const before=Yoin.editMask(keptRegions(),r.rate,r.dry[0].length,a,b);
  const after=Yoin.editMask([...keptRegions(),region],r.rate,r.dry[0].length,a,b);
  const differs=Number($('amount').value)>0 && r.delta.some(ch=>ch.subarray(a,b).some((v,i)=>v!==0 && before[i]!==after[i]));
  if(!differs){
    writeCopy('trialFeedback','この範囲では2版に差がありません。区間または処理量を変えてください。');return;
  }
  Object.assign(trial,{region,context:{start:Math.max(0,start-1),end:Math.min(length(),end+1)},
    restored:crypto.getRandomValues(new Uint8Array(1))[0]%2?'A':'B',heard:new Set()});
  writeCopy('trialContext','{0}〜{1}秒を比較します。A・Bとも前後最大1秒を含む同じ位置から再生します。',start.toFixed(3),end.toFixed(3));
  $('trialSetup').hidden=true;$('trialListen').hidden=false;
  writeCopy('trialFeedback','両方を聴いてから選んでください。');
  for(const side of ['A','B']){
    $('pick'+side).disabled=true;
    $('listen'+side).setAttribute('aria-pressed','false');
  }
}
async function audition(side){
  const current=trial;
  stop();
  editDifference(current.region,current.restored===side?[current.region]:[]);
  state.mode='wet';state.loop=current.context;state.pos=current.context.start;
  for(const s of ['A','B'])$('listen'+s).setAttribute('aria-pressed',String(s===side));
  await play();
  if(trial!==current||!state.nodes||$('listen'+side).getAttribute('aria-pressed')!=='true')return;
  current.heard.add(side);
  for(const s of ['A','B'])$('pick'+s).disabled=current.heard.size<2;
}
function closeComparison(){
  if(!trial)return;
  stop();
  if(trial.region)editDifference(trial.region);
  state.loop=trial.loop;state.pos=trial.pos;state.mode=trial.mode;
  $('unloop').hidden=!state.loop;
  $('saveExcerpt').hidden=!state.loop;
  trial=null;paint();
}
function chooseVersion(side){
  const {region,restored,heard}=trial;
  const priorRestorations=keptRegions().map(({start,end})=>({start,end}));
  const picked=side==='A'||side==='B';
  const preference=picked?(side===restored?'restored':'edited'):side;
  let resultText='仕上がりを維持しました。';
  if(preference==='restored'){
    let index=state.result.regions.findIndex(r=>r.start===region.start && r.end===region.end);
    if(index<0)index=state.result.regions.push({...region,custom:true})-1;
    state.keep.add(index);resultText='指定区間を原音に戻しました。';
  }
  choices.push({time:new Date().toISOString(),file:state.fileName,style:state.style,amount:Number($('amount').value),
    sourceFiles:state.demo?[cachedDemo.name]:[files.base,...(state.stems?[files.voice]:[])].map(file=>file.name),
    sampleRate:state.result.rate,priorRestorations,
    recording:state.style!=='resonance'&&$('recording').checked,...(state.style==='resonance'?{range:$('focusRange').value}:{}),stems:state.stems,overall:$('overallChoice').value,
    region,context:trial.context,restoredLabel:restored,auditioned:[...heard],response:side,preference});
  writeCopy('choiceSummary','原音に戻した版は{0}。{1} 記録 {2}件',restored,phrase(resultText),choices.length);
  $('exportChoices').hidden=false;
  closeComparison();$('compareDialog').close();drawRegions();
}
$('compareOpen').onclick=()=>openComparison();
$('prepareTrial').onclick=prepareComparison;
$('compareClose').onclick=()=>$('compareDialog').close();
$('compareDialog').onclose=closeComparison;
$('trialStop').onclick=()=>{stop();for(const s of ['A','B'])$('listen'+s).setAttribute('aria-pressed','false');};
for(const side of ['A','B']){
  $('listen'+side).onclick=()=>audition(side);
  $('pick'+side).onclick=()=>chooseVersion(side);
}
for(const outcome of ['tie','unsure'])$(outcome).onclick=()=>chooseVersion(outcome);
$('exportChoices').onclick=()=>{
  const data=JSON.stringify({version:'0.11.0',comparison:'local-mix-restoration',choices},null,2);
  const url=URL.createObjectURL(new Blob([data],{type:'application/json'})),a=document.createElement('a');
  a.href=url;a.download=state.fileName+'-fadera-choices.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
};
const navButtons=[...document.querySelectorAll('[data-view]')];
function showView(view){
  const active=navButtons.find(button=>button.dataset.view===view);
  if(!active)return;
  document.dispatchEvent(new CustomEvent('fadera:view',{detail:view}));
  if(view!=='editor'){stop();paint();}
  for(const button of navButtons){
    const selected=button===active;
    $(button.dataset.view+'View').hidden=!selected;
    if(selected)button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');
  }
  $('crumb').textContent=active.textContent.trim();
  if(view==='presets'){drawPresets();writeCopy('presetStatus','');}
  if(view==='history')drawHistory();
  if(view==='editor')paint();
  window.scrollTo(0,0);
  $(view+'Title').focus({preventScroll:true});
}
for(const button of navButtons)button.onclick=()=>showView(button.dataset.view);
$('toPresets').onclick=()=>{showView('presets');$('presetName').focus();};
function styleName(id){return styles.find(b=>b.dataset.style===id)?.querySelector('strong').textContent??id;}
function validSettings(p){return p&&styles.some(b=>b.dataset.style===p.style)&&typeof p.recording==='boolean'&&typeof p.auto==='boolean'&&Number.isInteger(p.amount)&&p.amount>=0&&p.amount<=100;}
function describeSettings(p){
  const detail=p.style==='resonance'?rangeLabel(p.range):t(p.recording?'実録音あり':'実録音なし');
  return [styleName(p.style),p.auto?t('処理量は自動'):t('処理量 {0}%',p.amount),detail].join(' · ');
}
function savedRange(range){return ['lower','upper'].includes(range)?range:'wide';}
function rangeLabel(range){return $('focusRange').querySelector('[value="'+savedRange(range)+'"]').textContent;}
function loadPresets(){
  const stored=JSON.parse(localStorage.getItem('fadera.presets')||'[]');
  if(!Array.isArray(stored)||!stored.every(p=>validSettings(p)&&typeof p.name==='string'))throw Error('invalid presets');
  return stored;
}
function listEntry(list,title,detail){
  const row=document.createElement('li'),copy=document.createElement('div'),label=document.createElement('strong');
  const sub=document.createElement('small'),actions=document.createElement('div');
  label.textContent=title;sub.textContent=detail;actions.className='entryActions';
  copy.append(label,sub);row.append(copy,actions);list.append(row);
  return actions;
}
function listButton(actions,label,onClick){
  const button=document.createElement('button');button.type='button';button.className='outlineButton';
  button.textContent=t(label);button.onclick=onClick;actions.append(button);return button;
}
function applyPreset(p){
  const range=savedRange(p.range);
  const reanalyze=state.style!==p.style||(p.style==='resonance'?$('focusRange').value!==range:$('recording').checked!==p.recording);
  state.style=p.style;
  $('focusRange').value=range;
  showStyleControls();
  for(const button of styles)button.setAttribute('aria-pressed',String(button.dataset.style===p.style));
  $('wet').textContent=styleName(p.style);
  $('recording').checked=p.recording;$('autoAmount').checked=p.auto;$('amount').value=p.amount;
  applyAmount();remember();showView('editor');
  if(reanalyze)refreshSound();else{levels();paint();}
  message(phrase('「{0}」を適用しました。',p.name));
}
function drawPresets(){
  $('currentPreset').textContent=describeSettings(currentSettings());
  const list=$('presetList');list.replaceChildren();
  let presets;
  try{presets=loadPresets();}catch{$('presetEmpty').hidden=false;writeCopy('presetEmpty','このブラウザーのプリセットを読み込めません。');return;}
  writeCopy('presetEmpty','保存したプリセットがここに並びます。');$('presetEmpty').hidden=presets.length>0;
  for(const p of presets){
    const actions=listEntry(list,p.name,describeSettings(p));
    listButton(actions,'適用',()=>applyPreset(p));
    listButton(actions,'削除',()=>{
      try{
        localStorage.setItem('fadera.presets',JSON.stringify(loadPresets().filter(item=>item.name!==p.name)));
        drawPresets();writeCopy('presetStatus','「{0}」を削除しました。',p.name);
      }catch{writeCopy('presetStatus','プリセットの削除を保存できませんでした。');}
    });
  }
}
$('presetForm').onsubmit=event=>{
  event.preventDefault();
  const name=$('presetName').value.trim();
  if(!name){writeCopy('presetStatus','プリセット名を入力してください。');$('presetName').focus();return;}
  try{
    const presets=loadPresets();
    if(presets.some(p=>p.name===name)){writeCopy('presetStatus','同じ名前が使われています。別の名前を入力してください。');return;}
    presets.unshift({name,...currentSettings()});localStorage.setItem('fadera.presets',JSON.stringify(presets));
    $('presetName').value='';drawPresets();writeCopy('presetStatus','「{0}」を保存しました。',name);
  }catch{writeCopy('presetStatus','このブラウザーにプリセットを保存できませんでした。');}
};
function clearHistory(){
  choices.length=0;writeCopy('choiceSummary','');$('exportChoices').hidden=true;
  if(!$('historyView').hidden)drawHistory();
}
function drawHistory(){
  const list=$('historyList');list.replaceChildren();
  $('historyEmpty').hidden=Boolean(choices.length);
  $('historyExport').hidden=!choices.length;
  writeCopy('historyName',choices.length?phrase('{0} · {1}件',choices[0].file,choices.length):'今回の比較');
  const decisions={restored:'原音に戻す',edited:'処理版を採用',tie:'同じくらい',unsure:'判断を保留'};
  for(const choice of [...choices].reverse()){
    const {start,end}=choice.region;
    const actions=listEntry(list,t('{0} – {1} 秒　{2}',start.toFixed(3),end.toFixed(3),phrase(decisions[choice.preference])),
      [styleName(choice.style),...(choice.range?[rangeLabel(choice.range)]:[]),t('処理量 {0}%',choice.amount)].join(' · '));
    const button=listButton(actions,'現在の設定で再生',()=>{showView('editor');seek(start,true,choice.region);});
    button.disabled=!state.result;
  }
}
function refreshWorkspaceLanguage(){
  document.querySelectorAll('#noteReport [data-copy]').forEach(button=>button.textContent=t(button.dataset.copy));
  $('crumb').textContent=navButtons.find(button=>button.hasAttribute('aria-current')).textContent.trim();
  $('wet').textContent=styleName(state.style);
  if(state.result)drawRegions();
  if(!$('presetsView').hidden)drawPresets();
  if(!$('historyView').hidden)drawHistory();
}
$('historyExport').onclick=()=>$('exportChoices').click();
try{
  const p=JSON.parse(localStorage.getItem('fadera.settings'));
  if(p && typeof p.auto==='boolean' && typeof p.recording==='boolean' && Number.isInteger(p.amount) && p.amount>=0 && p.amount<=100){
    $('recording').checked=p.recording;
    $('focusRange').value=savedRange(p.range);
    $('autoAmount').checked=p.auto;
    if(!p.auto)$('amount').value=p.amount;
    styles.find(b=>b.dataset.style===p.style)?.click();
    applyAmount();
  }
}catch{}
message('');
paint();
