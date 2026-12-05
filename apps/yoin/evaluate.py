"""Local evaluation: requires NumPy, SoundFile, Node and FFmpeg."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

import numpy as np
import soundfile as sf

APP=Path(__file__).resolve().parent


def power(x):
    return np.mean(x.astype(np.float64)**2)


def db(a,b):
    return 10*np.log10((a+1e-20)/(b+1e-20))


def loudness(x,sr,ff):
    cmd=[str(ff),"-v","info","-f","f32le","-ar",str(sr),"-ac",str(x.shape[1]),"-i","pipe:0",
         "-af","loudnorm=print_format=json","-f","null","-"]
    log=subprocess.run(cmd,input=x.astype("<f4").tobytes(),capture_output=True,check=True).stderr
    return float(re.search(rb'"input_i"\s*:\s*"(-?[\d.]+)"',log).group(1))


def known(out,node,benri_worker):
    # Each vendor take is excluded from the four recordings used to build the curve.
    true=[];dirty=[];ids=[];sr=44100
    repeat_seconds=.8
    for p in sorted((out/"holdout").glob("HiHat*.wav")):
        x,r=sf.read(p,always_2d=True)
        assert r==sr and x.shape[1]==2
        first=np.flatnonzero(np.max(abs(x),axis=1)>abs(x).max()*.025)[0]
        clip=np.zeros((round(sr*repeat_seconds),2))
        hit=x[first:first+round(sr*.62)]
        hit=hit*.48/abs(hit).max()
        start=round(.07*sr)
        clip[start:start+len(hit)]=hit
        t=np.arange(len(clip))/sr-.07
        # A known sustained high tone, with a different stereo image from the authentic cymbal.
        env=np.clip((t-.043)/.022,0,1)*np.clip((.25-t)/.045,0,1)
        artifact=np.column_stack([np.sin(t*2*np.pi*8230)+.4*np.sin(t*2*np.pi*11140),
                                   -.6*np.sin(t*2*np.pi*8230)+.47*np.sin(t*2*np.pi*11140)])
        damaged=clip+artifact*env[:,None]*.033
        true.extend([clip,clip]);dirty.extend([clip,damaged]);ids.append(p.stem)
    assert len(ids)==4
    dry=np.vstack(true)
    src=out/"validation-input.wav"; dest=out/"validation-output.wav"
    sf.write(src,np.vstack(dirty),sr,subtype="PCM_16")
    subprocess.run([str(node),str(APP/"run.cjs"),str(src),str(dest)],capture_output=True,check=True)
    y,_=sf.read(dest,always_2d=True);x,_=sf.read(src,always_2d=True)
    dry_only=out/"validation-decay-only.wav"
    subprocess.run([str(node),str(APP/"run.cjs"),str(src),str(dry_only),"--decay-only"],capture_output=True,check=True)
    options={"recording":y,"decay_only":sf.read(dry_only,always_2d=True)[0]}
    if benri_worker:
        vendor_out=out/"comparison"
        vendor_out.mkdir(exist_ok=True)
        subprocess.run([str(node),str(APP.parent/"refrain-repair/compare-worker.cjs"),str(benri_worker),
                        str(src),str(vendor_out)],capture_output=True,check=True)
        vendor=np.column_stack([np.fromfile(vendor_out/f"benri-{i}.f32",dtype="<f4") for i in range(2)])
        assert vendor.shape==x.shape
        # Remove the vendor's global loudness make-up, estimated on the unaffected low band.
        hz=np.fft.rfftfreq(len(x),1/sr)
        lo=(hz>=100)&(hz<1600)
        a=np.fft.rfft(x,axis=0)[lo]; b=np.fft.rfft(vendor,axis=0)[lo]
        correction=np.vdot(b,a).real/np.vdot(b,b).real
        options["benri_standard_level_aligned"]=vendor*correction
    steps=round(sr*repeat_seconds)
    result=[]
    for i,name in enumerate(ids):
        start=2*i*steps
        clean=slice(start,start+steps)
        damaged=slice(start+steps,start+2*steps)
        result.append(dict(take=name, conditions={key:{
                           "error_reduction_db":round(float(db(power(x[damaged]-dry[damaged]),power(audio[damaged]-dry[damaged]))),3),
                           "clean_change_vs_signal_db":round(float(db(power(audio[clean]-x[clean]),power(x[clean]))),2)}
                           for key,audio in options.items()}))
    return result


def pianist(out,node):
    result=[]
    for path in sorted((out/"holdout").glob("FF*.flac")):
        x,sr=sf.read(path,always_2d=True)
        if x.shape[1]==1:x=np.repeat(x,2,axis=1)
        onset=np.flatnonzero(np.max(abs(x),axis=1)>abs(x).max()*.025)[0]
        hit=x[onset:onset+round(.75*sr)]
        clean=np.zeros((sr,2)); start=round(.08*sr)
        clean[start:start+len(hit)]=hit*.52/abs(hit).max()
        # Estimate the played pitch from a recorded note whose letter name is known.
        base={"A":440,"B":493.883}[path.stem.split()[1][0]]
        options=np.array([base*.25,base*.5,base,base*2])
        arr=hit[:round(.30*sr)].mean(axis=1)
        f=np.fft.rfftfreq(len(arr),1/sr);sp=abs(np.fft.rfft(arr*np.hanning(len(arr))))
        salience=[sum(np.interp(z*np.arange(1,5),f,sp)/np.arange(1,5)) for z in options]
        f0=options[np.argmax(salience)]
        t=np.arange(sr)/sr-.08;env=np.clip((t-.070)/.035,0,1)*np.clip((.30-t)/.05,0,1)
        ring=(.028*np.sin(2*np.pi*5*f0*t)+.018*np.sin(2*np.pi*8*f0*t))*env
        dirty=clean+ring[:,None]*[1,.82]
        compiled=np.vstack((clean,dirty))
        src=out/"validation-piano-in.wav"; dest=out/"validation-piano-out.wav"
        sf.write(src,compiled,sr,subtype="PCM_24")
        subprocess.run([str(node),str(APP/"run.cjs"),str(src),str(dest)],capture_output=True,check=True)
        y,_=sf.read(dest,always_2d=True)
        r=json.loads(Path(str(dest)+".json").read_text())
        result.append(dict(recording=path.name, estimated_hz=f0, matched_harmonic_frames=r["toneFrames"],
                           error_reduction_db=round(float(db(power(dirty-clean),power(y[sr:]-clean))),3),
                           clean_change_vs_signal_db=round(float(db(power(y[:sr]-clean),power(clean))),2)))
    return result


def audition(out,master,ff,render_name="master-repair",preview_name="original-then-yoin"):
    r=json.loads((out/(render_name+".wav.json")).read_text())
    source,sr=sf.read(master,always_2d=True,dtype="float32")
    wet,s2=sf.read(out/(render_name+".wav"),always_2d=True,dtype="float32")
    assert sr==s2 and wet.shape==source.shape
    original=source*r["commonGain"]
    region=r["regions"][0]
    a=max(0,round((region["start"]-1.5)*sr));b=min(len(wet),round((region["end"]+1.5)*sr))
    clips=[original[a:b].copy(),wet[a:b].copy()]
    for c in clips:
        fade=np.linspace(0,1,round(.012*sr))[:,None]
        c[:len(fade)]*=fade;c[-len(fade):]*=fade[::-1]
    levels=[loudness(c,sr,ff) for c in clips]
    target=min(-17,*levels)
    clips=[c*10**((target-v)/20) for c,v in zip(clips,levels)]
    ab=np.vstack([clips[0],np.zeros((sr//2,2)),clips[1]])
    preview=out/(preview_name+".wav")
    sf.write(preview,ab,sr,subtype="PCM_24")
    saved,s=sf.read(preview,always_2d=True)
    assert s==sr and len(saved)==2*(b-a)+sr//2 and not saved[(b-a):(b-a)+sr//2].any()
    # Energy on non-overlapping 4096-sample Hann windows, across the complete master.
    bands=[(30,150),(150,2000),(2000,4500),(4500,9000),(9000,16000)]
    n=4096;hz=np.fft.rfftfreq(n,1/sr);win=np.hanning(n)[:,None]
    sums=np.zeros((len(bands),2));errors=np.zeros(len(bands))
    for i in range(0,len(wet)-n,n):
        sp=[np.fft.rfft(z[i:i+n]*win,axis=0) for z in (original,wet)]
        for j,(lo,hi) in enumerate(bands):
            sl=(hz>=lo)&(hz<hi)
            for k,v in enumerate(sp):sums[j,k]+=np.sum(abs(v[sl])**2)
            errors[j]+=np.sum(abs(sp[1][sl]-sp[0][sl])**2)
    return dict(duration_s=len(wet)/sr, channels=wet.shape[1], rate=sr, excerpt_source_s=[a/sr,b/sr],
                second_start_s=(b-a)/sr+.5,excerpt_lufs=[loudness(saved[:b-a],sr,ff),loudness(saved[-(b-a):],sr,ff)],
                full_band_energy_change_db={f"{lo}-{hi}":round(float(db(x[1],x[0])),3) for (lo,hi),x in zip(bands,sums)},
                full_band_delta_to_signal_db={f"{lo}-{hi}":round(float(db(err,x[0])),2) for (lo,hi),err,x in zip(bands,errors,sums)})


def three_way(out,master,ff,bench,window):
    report=json.loads((bench/"benri-report.json").read_text(encoding="utf-8"))
    assert report["inputSha256"]==hashlib.sha256(master.read_bytes()).hexdigest()
    sr=sf.info(master).samplerate
    first,last=[round(t*sr) for t in window]
    versions=[sf.read(master,start=first,stop=last,always_2d=True)[0],
              np.column_stack([np.memmap(bench/f"benri-{i}.f32",mode="r",dtype="<f4")[first:last] for i in range(2)]),
              sf.read(out/"master-repair.wav",start=first,stop=last,always_2d=True)[0]]
    fade=np.linspace(0,1,round(.012*sr))[:,None]
    for audio in versions:
        audio[:len(fade)]*=fade;audio[-len(fade):]*=fade[::-1]
    levels=[loudness(v,sr,ff) for v in versions]
    target=min(-17,*levels)
    versions=[v*10**((target-g)/20) for v,g in zip(versions,levels)]
    gap=np.zeros((sr//2,2))
    path=out/"original-benri-yoin.wav"
    sf.write(path,np.vstack((versions[0],gap,versions[1],gap,versions[2])),sr,subtype="PCM_24")
    stored,r=sf.read(path,always_2d=True);assert r==sr and abs(stored).max()<1
    n=last-first
    return dict(order=["original","Benri Lab standard","Yoin default"],source_seconds=window,
                starts_s=[i*(n/sr+.5) for i in range(3)],
                lufs=[loudness(stored[i*(n+len(gap)):i*(n+len(gap))+n],sr,ff) for i in range(3)])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ["out","node","ffmpeg","master"]:p.add_argument(name,type=Path)
    p.add_argument("--benri-worker",type=Path)
    p.add_argument("--second-master",type=Path)
    p.add_argument("--benri-song",type=Path)
    a=p.parse_args()
    result=dict(control=known(a.out,a.node,a.benri_worker),piano_control=pianist(a.out,a.node),
                song=audition(a.out,a.master,a.ffmpeg))
    if a.second_master:
        result["second_song"]=audition(a.out,a.second_master,a.ffmpeg,"picnic-repair","picnic-original-then-yoin")
    if a.benri_song:
        result["three_way"]=three_way(a.out,a.master,a.ffmpeg,a.benri_song,result["song"]["excerpt_source_s"])
    (a.out/"evaluation.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
