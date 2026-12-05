// Offline batch entry. Usage: node run.cjs INPUT.wav OUTPUT.wav [VOCALS.wav]
const fs = require('node:fs');
const path = require('node:path');
const engine = require('./engine.js');
const profiles = require('./profiles.json');
const options=process.argv.slice(2);
const style=options.find(s=>s.startsWith('--style='))?.slice(8) ?? 'decay';
const range=options.find(s=>s.startsWith('--range='))?.slice(8)??'wide';
const [input, output, vocals] = options.filter(s=>s!=='--decay-only' && !s.startsWith('--style=') && !s.startsWith('--range='));
if (!input || !output) throw Error('Usage: node run.cjs INPUT.wav OUTPUT.wav [VOCALS.wav]');
function read(p) {
  const b=fs.readFileSync(p);
  return engine.readWav(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));
}
const result=engine.process(read(input),vocals?read(vocals):null,profiles,()=>{},!options.includes('--decay-only'),style,range);
fs.writeFileSync(output,Buffer.from(engine.wav24(engine.render(result),result.rate)));
const report={mode:vocals?'stems':'master',input:path.basename(input),rate:result.rate,commonGain:result.trim,
              regions:result.regions,...result.stats};
fs.writeFileSync(output+'.json',JSON.stringify(report,null,2));
console.log(JSON.stringify(report));
