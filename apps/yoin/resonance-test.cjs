// Deterministic signal checks and an optional end-to-end check with the shipped demo.
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const fs=require('node:fs');
const engine=require('./engine.js');
const profiles=require('./profiles.json');
const sine=(hz,t)=>Math.sin(2*Math.PI*hz*t);
function amplitude(signal,rate,hz,start=.5,duration=.5){
  let real=0,imag=0;
  const offset=Math.round(start*rate),frames=Math.round(duration*rate);
  for(let i=offset;i<offset+frames;i++){
    real+=signal[i]*Math.cos(2*Math.PI*hz*i/rate);
    imag+=signal[i]*sine(hz,i/rate);
  }
  return 2*Math.hypot(real,imag)/frames;
}
function analyze(samples,rate,range='wide',voice=null){
  return engine.process({ch:[samples],rate},voice,profiles,()=>{},true,'resonance',range);
}
function checkSignals(){
  const measurements=[];
  for(const rate of [32000,44100,48000,96000]){
    const dry=Float32Array.from({length:rate*2},(_,i)=>{
      const t=i/rate;
      return .22*sine(440,t)+.08*sine(7146,t)+.06*sine(11734,t);
    });
    for(const range of ['wide','lower','upper']){
      const r=analyze(dry,rate,range),wet=engine.render(r)[0];
      const db=hz=>20*Math.log10(amplitude(wet,rate,hz)/amplitude(dry,rate,hz));
      assert(Math.abs(db(440))<.01);
      for(const [hz,excluded] of [[7146,range==='upper'],[11734,range==='lower']]){
        if(excluded)assert(Math.abs(db(hz))<.02);
        else assert(db(hz)<-4&&db(hz)>-6.1);
      }
      assert.deepEqual(engine.render(r,0)[0],dry);
      assert(r.regions.every(region=>Number.isFinite(region.focusHz)));
      if(rate===48000)measurements.push({range,tone7146Db:db(7146),tone11734Db:db(11734),tone440Db:db(440)});
    }
  }
  const rate=48000;
  const hits=Float32Array.from({length:rate},(_,i)=>{
    const t=(i/rate)%.25;
    return t<.02?.3*sine(7146,t)*Math.sin(Math.PI*t/.02)**2:0;
  });
  const short=analyze(hits,rate);
  const energy=signal=>signal.reduce((sum,x)=>sum+x*x,0);
  const attackError=energy(short.delta[0])/energy(hits);
  assert(attackError<1e-6);
  const backing=Float32Array.from({length:rate},(_,i)=>.11*sine(7146,i/rate));
  const voice=Float32Array.from(backing,(_,i)=>.13*sine(8200,i/rate));
  const separate=analyze(backing.slice(),rate),combined=analyze(backing.slice(),rate,'wide',{ch:[voice],rate});
  assert.deepEqual(separate.delta,combined.delta);
  const quiet=analyze(new Float32Array(rate),rate);
  assert.equal(quiet.stats.focus.activeFrames,0);
  assert.deepEqual(quiet.regions,[]);
  console.log(JSON.stringify({measurements,isolated20msHitErrorPowerRatio:attackError,stemCorrectionIdentical:true}));
}
async function checkBrowser(executablePath,html){
  const {chromium}=require('playwright');
  const browser=await chromium.launch({executablePath});
  try{
    const page=await browser.newPage({locale:'ja-JP',viewport:{width:390,height:844},acceptDownloads:true});
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.goto(pathToFileURL(path.resolve(html)).href);
    const ready=()=>page.waitForFunction(()=>state.result&&!state.job,null,{timeout:120000});
    await page.click('[data-style=resonance]');
    assert(await page.locator('#recordingControl').isHidden());
    await page.click('#demo');await ready();
    const info=await page.evaluate(()=>({title:state.fileName,regions:state.result.regions,stats:state.result.stats}));
    assert.equal(info.title,'何もなかったように青い');
    assert(info.regions.length>0&&info.regions[0].focusHz>=5000);
    await page.locator('#regions li').first().getByRole('button',{name:'区間を比較'}).click();
    assert(await page.locator('#trialListen').isVisible());
    await page.click('#listenA');await page.click('#listenB');
    const restored=await page.evaluate(()=>trial.restored);
    await page.click('#pick'+restored);
    await page.locator('#regions li button').first().click();
    const download=page.waitForEvent('download');
    await page.click('#saveExcerpt');
    const file=await download;
    assert(file.suggestedFilename().includes('resonance-wide'));
    const bytes=fs.readFileSync(await file.path());
    const wav=engine.readWav(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength));
    assert(Math.abs(wav.ch[0].length/wav.rate-3)<.001);
    const original=await page.evaluate(()=>{
      const r=state.result,index=Math.floor(state.loop.start*r.rate)+6000;
      return [...r.dry[0].slice(index,index+100)].map(x=>x*r.trim);
    });
    assert(original.every((x,i)=>Math.abs(x-wav.ch[0][6000+i])<2e-7));
    await page.selectOption('#focusRange','upper');await ready();
    assert.equal(await page.evaluate(()=>state.result.stats.focus.range),'upper');
    await page.click('[data-language=en]:visible');
    assert.equal(await page.locator('#focusControl span').innerText(),'Frequency range');
    await page.click('#toPresets');await page.fill('#presetName','Air only');await page.click('#presetForm button');
    assert((await page.locator('#presetList').innerText()).includes('9–15 kHz'));
    await page.click('[data-view=editor]');await page.click('[data-style=dtm]');await ready();
    await page.click('[data-view=presets]');await page.getByRole('button',{name:'Apply',exact:true}).click();await ready();
    assert.equal(await page.evaluate(()=>state.result.stats.focus.range),'upper');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({demo:info.title,duration:info.stats.seconds,firstRegion:info.regions[0],verified:'section A/B, restored WAV, range presets, mobile and English'}));
  }finally{await browser.close();}
}
checkSignals();
if(process.argv[2])checkBrowser(...process.argv.slice(2)).catch(error=>{console.error(error);process.exitCode=1;});
