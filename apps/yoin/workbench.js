// Local-only workspaces. Keep source files, decoded passages and recorder
// lifetimes separate from the main mix editor.
(() => {
  const slots = {check:0,score:0,listen:0};
  const rates = 48000;
  const playerUrls = new Map();
  let comparison, guide, captureFile, recording, pendingCapture=false;
  const responses = new Map();
  function status(group,key,...args){writeCopy(group+'Status',key,...args);}
  function detach(id){
    const a=$(id);a.pause();a.removeAttribute('src');a.load();a.hidden=true;
    if(playerUrls.has(id)){URL.revokeObjectURL(playerUrls.get(id));playerUrls.delete(id);}
  }
  function reset(group){
    slots[group]++;
    status(group,'');
    if(group==='check'){
      comparison=null;detach('checkAudio');
      for(const id of ['hearA','hearB','toMix'])$(id).disabled=true;
    }
    if(group==='score'){
      guide=null;$('noteRows').value='';$('noteReport').replaceChildren();
      $('midiOut').disabled=$('audit').disabled=true;
      detach('guideAudio');detach('renderAudio');
    }
  }
  async function job(group,fn){
    const ticket=++slots[group];
    const current=()=>{if(ticket!==slots[group])throw new DOMException('Superseded','AbortError');};
    status(group,'音源を準備中…');
    try{await fn(current);}
    catch(e){if(ticket===slots[group]&&e.name!=='AbortError')status(group,e.message&&Object.hasOwn(EN,e.message)?e.message:'音源を読み込めません。PCM WAVでもう一度お試しください。');}
  }
  function value(id){
    const n=$(id).valueAsNumber;
    if(!Number.isFinite(n)||!$(id).validity.valid)throw Error('開始時刻と長さを確認してください。');
    return n;
  }
  function file(id){
    const f=$(id).files[0];
    if(!f)throw Error('必要な音源を選択してください。');
    return f;
  }
  async function decode(f,current){
    if(f.size>245*1024*1024)throw Error('ファイルが大きすぎます。短い音源を選択してください。');
    const duration=await mediaDuration(f,new AbortController().signal);current();
    if(Number.isFinite(duration)&&duration*rates>30e6)throw Error('ファイルが大きすぎます。短い音源を選択してください。');
    const decoder=new OfflineAudioContext(2,1,rates);
    const bytes=await f.arrayBuffer();current();
    const audio=await decoder.decodeAudioData(bytes);current();
    if(audio.length>30e6||audio.numberOfChannels>2)throw Error('モノラルまたはステレオの短い音源を選択してください。');
    return Array.from({length:audio.numberOfChannels},(_,c)=>audio.getChannelData(c));
  }
  function excerpt(ch,start,len){
    const i=Math.round(start*rates),n=Math.round(len*rates);
    if(i<0||n<1||i+n>ch[0].length)throw Error('指定区間が音源の長さを超えています。');
    return ch.map(lane=>lane.slice(i,i+n));
  }
  function wav(ch){return new Blob([Yoin.wav24(ch,rates)],{type:'audio/wav'});}
  function player(id,ch,gain=1){
    detach(id);
    const url=URL.createObjectURL(wav(gain===1?ch:ch.map(l=>l.map(v=>v*gain))));
    playerUrls.set(id,url);$(id).src=url;$(id).hidden=false;
  }
  function download(blob,name){
    const a=document.createElement('a'),url=URL.createObjectURL(blob);
    a.download=name;a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
  }
  const workerCode=$('phraseDSP').textContent+'\nonmessage=({data})=>postMessage(PhraseTools[data.op](...data.args));';
  function calculate(op,args){
    const url=URL.createObjectURL(new Blob([workerCode],{type:'text/javascript'}));
    return new Promise((resolve,reject)=>{
      const w=new Worker(url);URL.revokeObjectURL(url);
      w.onmessage=e=>{w.terminate();resolve(e.data);};
      w.onerror=()=>{w.terminate();reject(Error('解析に失敗しました。'));};
      w.postMessage({op,args});
    });
  }
  $('checkRun').onclick=()=>{
    reset('check');
    job('check',async current=>{
      const aFile=captureFile||file('checkA'),bFile=file('checkB');
      const len=value('checkLen'),a=excerpt(await decode(aFile,current),value('posA'),len);
      const fullB=await decode(bFile,current);
      let pos=value('posB');
      if($('align').checked){
        status('check','同じ箇所を検索中…');
        const found=await calculate('locate',[a,fullB,rates]);current();
        if(found===null)throw Error('位置を特定できません。自動検索を外してBの開始秒を指定してください。');
        pos=Math.min(found,fullB[0].length/rates-len);$('posB').value=pos.toFixed(2);
      }
      const b=excerpt(fullB,pos,len);
      const rms=[a,b].map(ch=>Math.sqrt(PhraseTools.energy(ch,0,ch[0].length)));
      if(Math.min(...rms)<1e-6)throw Error('選択した区間に比較できる音がありません。');
      comparison={clips:[a,b],gain:rms.map(v=>Math.min(...rms)/v),file:bFile,pos};
      for(const id of ['hearA','hearB','toMix'])$(id).disabled=false;
      status('check','Bの開始 {0} 秒。区間RMSの差（B−A）は {1} dB。',pos.toFixed(2),(20*Math.log10(rms[1]/rms[0])).toFixed(2));
    });
  };
  for(const [i,id] of ['hearA','hearB'].entries())$(id).onclick=()=>{
    if(!comparison)return;
    player('checkAudio',comparison.clips[i],$('match').checked?comparison.gain[i]:1);
    $('checkAudio').play().catch(()=>{});
  };
  $('match').onchange=()=>detach('checkAudio');
  $('toMix').onclick=()=>{if(comparison){setMode(false);acceptFile('base',comparison.file,{pos:comparison.pos,playing:false});}};
  for(const id of ['checkA','checkB','posA','posB','checkLen','align'])$(id).addEventListener('input',()=>{
    if(id==='checkA'){captureFile=null;cancelCapture();writeCopy('captureInfo','');}
    reset('check');
  });

  function cancelCapture(){if(recording)recording.finish(false);}
  $('capture').onclick=async()=>{
    if(recording){recording.finish(true);return;}
    if(pendingCapture)return;
    if(!navigator.mediaDevices?.getDisplayMedia){status('check','タブ音声共有に未対応です。基準音源をファイルで選択してください。');return;}
    reset('check');const ticket=slots.check;
    let stream,ctx,closed=false,timer,source,node;
    const chunks=[[],[]];let count=0;
    function finish(keep){
      if(closed)return;closed=true;clearTimeout(timer);
      stream?.getTracks().forEach(track=>track.stop());source?.disconnect();node?.disconnect();
      if(ctx)ctx.close().catch(()=>{});
      recording=null;pendingCapture=false;writeCopy('capture','タブ音声を12秒取り込む');
      if(keep&&count>=rates){
        const channels=chunks.map(parts=>{
          const result=new Float32Array(count);let pos=0;
          for(const part of parts){result.set(part,pos);pos+=part.length;}return result;
        });
        captureFile=new File([wav(channels)],'tab-reference.wav',{type:'audio/wav'});
        $('checkA').value='';$('posA').value=0;$('checkLen').value=Math.min(Number($('checkLen').value)||5,Math.floor(count/rates));
        reset('check');writeCopy('captureInfo','基準にタブ音声 {0} 秒を設定しました。',(count/rates).toFixed(1));
        status('check','基準にタブ音声 {0} 秒を設定しました。',(count/rates).toFixed(1));
      }else if(keep)status('check','録音が短すぎます。1秒以上再生してください。');
    }
    try{
      pendingCapture=true;
      stream=await navigator.mediaDevices.getDisplayMedia({video:true,audio:true});
      if(ticket!==slots.check||$('checkView').hidden){finish(false);return;}
      if(!stream.getAudioTracks().length)throw Error('タブの音声を共有する設定で選び直してください。');
      ctx=new AudioContext({sampleRate:rates});
      const processor=`class Capture extends AudioWorkletProcessor{
        process(inputs){const x=inputs[0];if(x&&x[0])this.port.postMessage([x[0],x[1]||x[0]]);return true;}
      }registerProcessor('fadera-capture',Capture);`;
      await ctx.audioWorklet.addModule('data:text/javascript;base64,'+btoa(processor));
      if(ticket!==slots.check||$('checkView').hidden){finish(false);return;}
      source=ctx.createMediaStreamSource(new MediaStream(stream.getAudioTracks()));
      node=new AudioWorkletNode(ctx,'fadera-capture');source.connect(node);node.connect(ctx.destination);
      node.port.onmessage=({data})=>{
        if(closed)return;
        const n=Math.min(data[0].length,12*rates-count);
        for(let c=0;c<2;c++)chunks[c].push(data[c].slice(0,n));
        count+=n;if(count>=12*rates)finish(true);
      };
      recording={finish};stream.getTracks().forEach(track=>track.addEventListener('ended',()=>finish(true)));
      writeCopy('capture','録音を終了');status('check','タブ音声を録音中…');await ctx.resume();
      if(!closed)timer=setTimeout(()=>finish(true),13000);
    }catch(e){finish(false);if(ticket===slots.check)status('check',Object.hasOwn(EN,e.message)?e.message:'タブ音声を取得できませんでした。音源ファイルも使用できます。');}
  };

  function rows(){
    const text=$('noteRows').value.trim();
    if(!text||text.length>30000)throw Error('音符の行を確認してください。');
    let previous=0;
    return text.split(/\r?\n/).map(line=>{
      const m=line.trim().match(/^(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+(\d+)(?:\s+(.*))?$/);
      if(!m)throw Error('音符の行を確認してください。');
      const [start,end,pitch]=m.slice(1,4).map(Number),lyric=m[4]||'';
      if(!Number.isFinite(end)||start<previous||end-start<.002||end>guide.duration+.001||pitch>127||lyric.length>128)throw Error('音符の行を確認してください。');
      previous=end;return {start,end,pitch,lyric};
    });
  }
  $('transcribe').onclick=()=>{
    reset('score');job('score',async current=>{
      const start=value('scoreStart'),duration=value('scoreLen');
      const ch=excerpt(await decode(file('guideVoice'),current),start,duration);
      status('score','音符を解析中…');
      const found=await calculate('notes',[ch,rates]);current();
      if(!found.length)throw Error('音高を特定できません。単独の歌声を選んでください。');
      guide={duration};player('guideAudio',ch);
      $('noteRows').value=found.map(n=>[n.start.toFixed(3),n.end.toFixed(3),n.pitch].join(' ')).join('\n');
      $('midiOut').disabled=$('audit').disabled=false;status('score','{0}音を検出。各行の末尾に歌詞を入力できます。',found.length);
    });
  };
  for(const id of ['guideVoice','scoreStart','scoreLen'])$(id).oninput=()=>reset('score');
  $('midiOut').onclick=()=>{
    try{download(new Blob([PhraseTools.midi(rows())],{type:'audio/midi'}),'fadera-phrase.mid');status('score','MIDIを保存しました。歌詞の文字コードはUTF-8です。');}
    catch(e){status('score',e.message);}
  };
  function clearAudit(){slots.score++;$('noteReport').replaceChildren();detach('renderAudio');}
  for(const id of ['renderVoice','renderStart','noteRows'])$(id).oninput=clearAudit;
  $('audit').onclick=()=>job('score',async current=>{
    clearReport();const expected=rows();
    const full=await decode(file('renderVoice'),current);
    const offset=value('renderStart'),duration=Math.min(guide.duration,full[0].length/rates-offset);
    if(duration<.05)throw Error('指定区間が音源の長さを超えています。');
    const ch=excerpt(full,offset,duration);
    const rendered=await calculate('notes',[ch,rates]);current();player('renderAudio',ch);
    let next=0,matched=0;
    const list=document.createElement('ol');
    for(const [index,n] of expected.entries()){
      while(next<rendered.length && rendered[next].start<n.start-.18)next++;
      let best=-1;
      for(let j=next;j<rendered.length&&rendered[j].start<=n.start+.18;j++){
        if(Math.abs(rendered[j].pitch-n.pitch)<=2 && (best<0||Math.abs(rendered[j].start-n.start)<Math.abs(rendered[best].start-n.start)))best=j;
      }
      const item=document.createElement('li');
      item.textContent=n.start.toFixed(2)+' s · '+(n.lyric||n.pitch)+' · ';
      if(best<0)item.textContent+='—';
      else{
        const r=rendered[best];next=best+1;matched++;
        const offset=r.start-n.start;
        item.textContent+=Math.round(offset*1000)+' ms / '+(r.pitch-n.pitch)+' st';
        const previous=expected[index-1];
        const touching=previous && Math.abs(previous.end-n.start)<.001;
        const min=touching?previous.start+.01:(previous?.end||0);
        const adjusted=Math.round(Math.max(min,Math.min(n.end-.01,n.start-offset))*1000)/1000;
        if(min<=n.end-.01 && Math.abs(adjusted-n.start)>=.01){
          const button=document.createElement('button');
          button.type='button';button.className='outlineButton';
          button.dataset.copy='開始時刻を補正';
          button.textContent=t(button.dataset.copy);
          button.onclick=()=>{
            if(touching)previous.end=adjusted;
            n.start=adjusted;
            $('noteRows').value=expected.map(note=>[note.start.toFixed(3),note.end.toFixed(3),note.pitch,note.lyric].join(' ').trimEnd()).join('\n');
            clearAudit();$('renderVoice').value='';
            status('score','開始時刻を補正しました。MIDIを保存し、再レンダーして確認してください。');
          };
          item.append(' ',button);
        }
      }
      list.append(item);
    }
    $('noteReport').append(list);
    status('score','{0}/{1}音を対応付けました。表示はレンダーの推定発音開始差と半音差です。',matched,expected.length);
  });
  function clearReport(){$('noteReport').replaceChildren();detach('renderAudio');}
  function base64(blob){
    return new Promise((resolve,reject)=>{const reader=new FileReader();
      reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=reject;reader.readAsDataURL(blob);
    });
  }
  $('packet').onclick=()=>job('listen',async current=>{
    const len=value('listenLen');
    const clips=[];
    for(const [id,pos] of [['sourceListenA','listenStart'],['sourceListenB','listenBStart']]){
      if(id==='sourceListenB'&&!$(id).files.length)continue;
      const ch=excerpt(await decode(file(id),current),value(pos),len);
      clips.push(await base64(wav(ch)));current();
    }
    const test=crypto.randomUUID(),data={test,lang:language,clips};
    const html=LISTENER_TEMPLATE.replace('LISTENING_PAYLOAD',()=>JSON.stringify(data));
    download(new Blob([html],{type:'text/html;charset=utf-8'}),'fadera-listen-'+test+'.html');
    status('listen','試聴テストを保存しました。回答JSONにはテストIDと再生した版が入ります。');
  });
  for(const id of ['sourceListenA','sourceListenB','listenStart','listenBStart','listenLen'])$(id).oninput=()=>reset('listen');
  $('responses').onchange=async()=>{
    const originals=Array.from($('responses').files);$('responses').value='';
    let invalid=0,added=0;
    for(const f of originals){
      try{
        if(f.size>8192)throw Error();
        const r=JSON.parse(await f.text());
        if(r?.format!=='fadera-listen-1'||typeof r.id!=='string'||!/^\d+-\d+-\d+$/.test(r.id)||typeof r.test!=='string'||!/^[-0-9a-f]{36}$/.test(r.test)||!['A','B'].includes(r.variant)||typeof r.answer!=='string'||!r.answer.trim()||r.answer.length>240)throw Error();
        const key=r.test+'/'+r.id;if(responses.has(key))continue;
        responses.set(key,r);added++;
        const item=document.createElement('li');item.textContent=r.test.slice(0,8)+' · '+r.variant+' · '+r.answer;$('answers').append(item);
      }catch{invalid++;}
    }
    status('listen','新規回答 {0} 件、読み取りエラー {1} 件。',added,invalid);
  };
  for(const a of document.querySelectorAll('.labView audio'))a.addEventListener('play',()=>{
    document.querySelectorAll('.labView audio').forEach(other=>{if(other!==a)other.pause();});
  });
  document.addEventListener('fadera:view',event=>{
    document.querySelectorAll('.labView audio').forEach(a=>a.pause());
    if(event.detail!=='check'){cancelCapture();if(pendingCapture)slots.check++;}
  });
})();
