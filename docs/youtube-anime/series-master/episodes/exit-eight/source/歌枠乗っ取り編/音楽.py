import random
def dance_mix(buf,st,n):
 # Four bars of original B minor / G / D / A dance backing under Miku's continuous vocal.
 beat=60/128;start=st/R*1000+.2
 def put(sec,samples,level=1):
  off=round(sec*R)*2;end=min(len(buf)-off,len(samples))
  if end>0:buf[off:off+end]=audioop.add(buf[off:off+end],audioop.mul(samples[:end],2,level),2)
 def synth(length,fn):
  return array.array('h',(max(-30000,min(30000,round(fn(i/R,i)))) for i in range(round(length*R)))).tobytes()
 kick=synth(.33,lambda t,i:7700*math.exp(-15*t)*math.sin(2*math.pi*(48*t+3*(1-math.exp(-47*t))))+1700*math.exp(-160*t)*math.sin(2*math.pi*1900*t))
 rng=random.Random(128);last=0
 noise=[]
 for i in range(round(R*.36)):
  v=rng.uniform(-1,1);noise.append((v-last)*.5);last=v
 hat=synth(.10,lambda t,i:3640*noise[i]*math.exp(-54*t))
 clap=synth(.21,lambda t,i:5100*noise[i]*math.exp(-18*t)*(.54+.46*abs(math.cos(146*t)))+1000*math.exp(-25*t)*math.sin(2*math.pi*182*t))
 def hz(m):return 440*2**((m-69)/12)
 def harmon(f,t):return sum(math.sin(2*math.pi*f*t*j)/j for j in range(1,6))
 for k in range(16):
  at=start+k*beat;root=[35,31,38,33][k//4]
  put(at,kick)
  if k%2:put(at+.014,clap)
  put(at+beat*.5,hat,.85)
  for j in (0,1):
   f=hz(root+(12 if j and k%2 else 0));dur=beat*.42
   bass=synth(dur,lambda t,i:3150*min(1,t/.009,max(0,(dur-t)/.045))*math.exp(-3*t)*(math.sin(math.tau*f*t)+.24*harmon(f*2,t)))
   put(at+j*beat*.5,bass)
  for j in range(2):
   f=hz(root+24+[0,7,12,7][(k+j)%4]);dur=beat*.22
   lead=synth(dur,lambda t,i:980*min(1,t/.008,max(0,(dur-t)/.033))*math.exp(-5*t)*(harmon(f,t)+.6*harmon(f*1.006,t)))
   put(at+beat*(.25+j*.5),lead)
  if k%4 in (0,3):
   fs=[hz(root+24+x) for x in (0,3 if k<4 else 4,7)];dur=.22
   stab=synth(dur,lambda t,i:1150*min(1,t/.016)*math.exp(-14*t)*sum(harmon(f,t) for f in fs))
   put(at+.035,stab)
 for j in range(3):put(start+beat*(15+j*.25),clap,.48+j*.15)
def handoff_mix(buf,st,n):
 rng=random.Random(808);start=st/F
 def noise(at,dur,volume):
  v=0;samples=array.array('h')
  for i in range(round(R*dur)):
   v=.63*v+.37*rng.uniform(-1,1);samples.append(round(volume*v*math.sin(math.pi*i/(R*dur))**1.8))
  off=round((start+at)*R)*2;raw=samples.tobytes();buf[off:off+len(raw)]=audioop.add(buf[off:off+len(raw)],raw,2)
 for at in [2.6,3.04,3.48]:noise(at,.27,5300)
 tone(start+6.21,116,3900,.15,-64);tone(start+6.56,93,3200,.15,-42)
