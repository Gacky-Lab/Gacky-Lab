// Exercise the shipped page with real audio containers. All fixtures stay in the test directory.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
const engine=require('./engine.js');
const [browserExe,html,ffmpeg,source,dir]=process.argv.slice(2).map(p=>path.resolve(p));
const formats={wav:'pcm_s16le',aiff:'pcm_s16be',flac:'flac',mp3:'libmp3lame',m4a:'aac',aac:'aac',ogg:'libvorbis',opus:'libopus',webm:'libopus'};
function encode(name,codec,rate=48000){
  const file=path.join(dir,name);
  const precision=codec==='flac'?['-sample_fmt','s16']:[];
  execFileSync(ffmpeg,['-v','error','-nostdin','-y','-ss','10','-t','3','-i',source,'-map_metadata','-1','-ac','2','-ar',String(rate),'-c:a',codec,...precision,file]);
  return file;
}
async function run(){
  fs.mkdirSync(dir,{recursive:true});
  const browser=await chromium.launch({executablePath:browserExe});
  try{
    const page=await browser.newPage({locale:'ja-JP',acceptDownloads:true}),requests=[],errors=[];
    page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url());});
    page.on('pageerror',e=>errors.push(e.message));
    await page.goto(pathToFileURL(html).href);
    const ready=async()=>{
      await page.waitForFunction(()=>state.result&&!state.job||document.getElementById('status').classList.contains('error'),null,{timeout:30000});
      assert.equal(await page.locator('#save').isEnabled(),true,await page.locator('#status').innerText());
    };
    for(const [ext,codec] of Object.entries(formats)){
      const file=encode('kakera.'+ext,codec);
      await page.locator('#baseFile').setInputFiles(file);await ready();
      await page.locator('#play').click();await page.waitForFunction(()=>Boolean(state.nodes));await page.locator('#play').click();
      const [download]=await Promise.all([page.waitForEvent('download'),page.locator('#save').click()]);
      assert.equal(download.suggestedFilename(),'kakera-fadera-live.wav');
      const bytes=fs.readFileSync(await download.path()),wav=engine.readWav(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength));
      assert.equal(wav.rate,48000);assert.equal(wav.ch.length,2);
      assert(Math.abs(wav.ch[0].length/48000-3)<.05);assert(wav.ch[0].some(v=>Math.abs(v)>.01));
      if(['wav','aiff'].includes(ext)){
        const copy=path.join(dir,'rendered-wav.pcm');
        if(ext==='wav')fs.writeFileSync(copy,bytes);else assert(bytes.equals(fs.readFileSync(copy)),ext+' should preserve the source PCM');
      }
      if(ext==='flac'){
        // Browser PCM conversion can normalize positive and negative integers differently.
        const raw=fs.readFileSync(path.join(dir,'kakera.wav'));
        const reference=engine.readWav(raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength));
        assert(await page.evaluate(channels=>channels.every((channel,c)=>channel.every((v,i)=>
          Math.abs(v-state.result.dry[c][i])<1/32768)),reference.ch.map(channel=>Array.from(channel))));
      }
      console.log(ext+' completed');
    }
    // Both a compressed-only pair and a WAV/MP3 pair must work in either slot.
    await page.locator('#two').click();
    const bed=page.locator('#baseFile'),voice=page.locator('#voiceFile');
    await bed.setInputFiles(path.join(dir,'kakera.m4a'));await voice.setInputFiles(path.join(dir,'kakera.mp3'));await ready();
    assert.equal(await page.evaluate(()=>state.result.rate),48000);
    const wav44=encode('bed44.wav','pcm_s16le',44100),mp44=encode('voice44.mp3','libmp3lame',44100);
    await bed.setInputFiles(wav44);await voice.setInputFiles(mp44);await ready();
    assert.equal(await page.evaluate(()=>state.result.rate),44100);
    await bed.setInputFiles(mp44);await voice.setInputFiles(wav44);await ready();
    assert.equal(await page.evaluate(()=>state.result.rate),44100);
    await page.locator('#one').click();
    await bed.setInputFiles({name:'broken.mp3',mimeType:'audio/mpeg',buffer:Buffer.alloc(100)});
    await page.waitForFunction(()=>document.getElementById('status').classList.contains('error'));
    assert(await page.locator('#save').isDisabled());
    await bed.setInputFiles(path.join(dir,'kakera.mp3'));await ready();
    assert.deepEqual(requests,[]);assert.deepEqual(errors,[]);
    console.log('Stem pairs, 44.1 kHz WAV rate, failure recovery and offline operation verified');
  }finally{await browser.close();}
}
run().catch(e=>{console.error(e);process.exitCode=1;});
