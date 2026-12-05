"""Measure relative spectral decay in recorded one-shots. Build-time only."""
import argparse
import base64
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import soundfile as sf


TIMES = [.024, .055, .085, .125, .185, .26, .36]
EDGES = [2000, 4200, 6200, 9000, 13000, 18500]


def profile(path, note=None):
    x, rate = sf.read(path, always_2d=True)
    volume = np.max(np.abs(x), axis=1)
    onset = np.flatnonzero(volume > .025*volume.max())[0]
    x = x[onset:]
    n = 2**round(np.log2(rate*.043))
    hz = np.fft.rfftfreq(n, 1/rate)
    bands = [(hz >= a) & (hz < b) for a,b in zip(EDGES,EDGES[1:])]
    if note is not None:
        f = 440*2**((note-69)/12)
        hs = [abs(hz-i*f) < max(1.5*rate/n,.018*i*f) for i in range(1,13)]
        bands = [np.any(part,axis=0) for part in [hs[:3],hs[3:6],hs[6:]]]
    energy = []
    for t in TIMES:
        pos=max(0,round(t*rate)-n//2)
        frame=np.zeros((n,x.shape[1]))
        excerpt=x[pos:pos+n]
        frame[:len(excerpt)]=excerpt
        spectrum=np.mean(abs(np.fft.rfft(frame*np.hanning(n)[:,None],axis=0))**2,axis=1)
        energy.append([10*np.log10(np.sum(spectrum[b])+1e-15) for b in bands])
    change=np.array(energy)-np.array(energy[0])
    return change-change[:,:1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for opt in ("piano","hats","out"):
        p.add_argument(opt,type=Path)
    args=p.parse_args()
    sources={}
    pitched=[]
    percussion=[]
    grains=[]
    for path in sorted(args.piano.glob("*.mp3")):
        m=re.fullmatch(r"(C|Ds|Fs|A)(\d)",path.stem)
        if m:
            key=(int(m[2])+1)*12+{"C":0,"Ds":3,"Fs":6,"A":9}[m[1]]
            pitched.append((key,profile(path,key)))
            sources[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
    for path in sorted(args.hats.glob("HiHat*.wav")):
        percussion.append(profile(path))
        sources[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
        x,rate=sf.read(path,always_2d=True)
        onset=np.flatnonzero(np.max(abs(x),axis=1)>abs(x).max()*.025)[0]
        wave=x[onset:].mean(axis=1)
        wave=np.interp(np.arange(round(.40*44100))*rate/44100,np.arange(len(wave)),wave,right=0)
        # Store only the CC0 hat grains. Piano reference files never enter the app.
        pcm=np.rint(wave/max(abs(wave).max(),1e-8)*32000).astype("<i2")
        grains.append(base64.b64encode(pcm.tobytes()).decode("ascii"))
    assert len(pitched)>=8 and len(percussion)>=3
    # Keep a permissive envelope across the references, rather than matching one hit.
    def serialize(values):
        return np.round(np.quantile(values,.70,axis=0),2).tolist()
    data=dict(times=TIMES, edges=EDGES, hats=serialize(percussion),grains=grains,grainRate=44100,
              piano=[dict(note=anchor,curve=serialize([curve for key,curve in pitched if abs(key-anchor)<=9]))
                     for anchor in [45,57,69,81]],source_sha256=sources)
    args.out.write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
