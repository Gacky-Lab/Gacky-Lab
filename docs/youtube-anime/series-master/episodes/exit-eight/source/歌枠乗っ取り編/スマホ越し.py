from pathlib import Path
import sys,math,subprocess,struct,wave
from PIL import Image,ImageDraw,ImageChops,ImageOps
D=Path(__file__).resolve().parent
O=D/'スマホ越し編';O.mkdir(exist_ok=True)
old=D.parent/'証明写真編'/'visual.py'
ns={'__file__':str(old)}
exec(old.read_text('utf-8-sig').split('proc=subprocess.Popen')[0],ns)
ff=ns['ff'];W,H=864,486
prev=(D.parent/'悲鳴即終了編'/'本編.py').read_text('utf-8-sig')
exec(prev[prev.index('cl=lambda'):prev.index('@lru_cache(1024)')])
src=(D/'本編.py').read_text('utf-8-sig')
exec(src[src.index('def atlas'):src.index('# Composite')])
exec(src[src.index('def focus'):src.index('def feed')])
def frame(j,reverse):
 t=j/24; im=ns['back']('normal',6).copy()
 # Feet follow the diagonal from the corridor vanishing point.
 q=1 if reverse else ease(t/2.4)
 x=603-46*q; height=176+69*q; face=204-37*q
 clerk(im,'plain',x,face,height)
 doll(im,'M',327,422,215,0 if reverse else [0,1,2,1,0][j//3%5])
 if reverse:
  cx=x;cy=face+38+390*ease((t-.38)/.92)
 else:
  cx=327+(x-327)*ease((t-1.1)/1.23)
  cy=248+(face+38-248)*ease((t-1.1)/1.23)+375*(1-ease(t/.73))
 augmented=im.copy()
 on=reverse or t>=2.62
 if on:
  # Replace the person inside the glass. The unfiltered plate stays aligned behind it.
  augmented=ns['back']('normal',6).copy();clerk(augmented,'filter',x,face,height);doll(augmented,'M',327,422,215,0 if reverse else [0,1,2,1,0][j//3%5])
 focus(augmented,x if on else cx,face+6 if on else 267+(face+6-267)*ease((t-1.15)/1.32),81,82)
 w,h=287,173;left,top=round(cx-w/2),round(cy-h/2)
 if top<H:
  box(im,(left-9,top-8,left+w+9,top+h+8),'#242a30','#606d74',16)
  im.paste(augmented.crop((left,top,left+w,top+h)),(left,top))
  dr=ImageDraw.Draw(im);dr.ellipse((left+12,top+11,left+20,top+19),fill='#ff5360');dr.text((left+25,top+4),'LIVE',font=ns['font'](13),fill='#383339',stroke_width=1,stroke_fill='white')
 if reverse and t>1.56:
  # Once the phone is lowered, hold the man's deadpan face for the reaction.
  im=ns['zoom'](im,1+.35*ease((t-1.56)/1.22),.78,.36)
 if not reverse:
  cap=ns['caption']('今日は「８番出口」やります。' if t<1.92 else '異変を見つけたら、すぐ戻ります。','M');im.paste(cap,(0,0),cap)
 return im
srcmp=next((D/'アンコール投票版').glob('無職*.mp4'))
def run(a):subprocess.run([ff,'-v','error','-y',*map(str,a)],check=True)
for name,rev in [('挨拶',False),('二度見',True)]:
 enc=subprocess.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','864x486','-r','24','-i','-','-c:v','libx264','-pix_fmt','yuv420p',str(O/(name+'.mp4'))],stdin=subprocess.PIPE)
 for j in range(108):enc.stdin.write(frame(j,rev).tobytes())
 enc.stdin.close();assert enc.wait()==0
with wave.open(str(O/'足音.wav'),'wb') as a:
 a.setparams((1,2,48000,0,'NONE','not compressed'))
 for k in range(9):
  buf=bytearray()
  for i in range(24000):
   t=i/48000
   val=(900 if k in (3,5,7) else 0)*math.exp(-38*t)*math.sin(2*math.pi*(90-23*t)*t)
   buf.extend(struct.pack('<h',int(val)))
  a.writeframes(buf)
out=O/'無職ミクの８番出口・スマホ越しの異変.mp4'
run(['-i',srcmp,'-i',O/'挨拶.mp4','-i',O/'二度見.mp4','-i',O/'足音.wav','-filter_complex','[0:a]atrim=end=4.5,asetpts=PTS-STARTPTS[a];[0:v]trim=start=4.5:end=9.5,setpts=PTS-STARTPTS[v1];[0:a]atrim=start=4.5:end=9.5,asetpts=PTS-STARTPTS[a1];[3:a]aformat=sample_rates=48000:channel_layouts=stereo[a2];[0:v]trim=start=21.5,setpts=PTS-STARTPTS[v3];[0:a]atrim=start=21.5,asetpts=PTS-STARTPTS[a3];[1:v][a][v1][a1][2:v][a2][v3][a3]concat=n=4:v=1:a=1[v][s]','-map','[v]','-map','[s]','-c:v','libx264','-preset','veryfast','-threads','4','-crf','16','-c:a','aac','-movflags','+faststart',out])
run(['-xerror','-i',out,'-f','null','-'])
run(['-i',out,'-t','16','-c:v','libx264','-c:a','aac','-movflags','+faststart',O/'冒頭16秒.mp4'])
sheet=Image.new('RGB',(720,270))
for k,(j,r) in enumerate([(0,False),(22,False),(49,False),(76,False),(17,True),(68,True)]):
 sheet.paste(frame(j,r).resize((240,135)),(k%3*240,k//3*135))
sheet.save(O/'確認.jpg')
