from pathlib import Path
import sys,math,array,wave,subprocess,audioop
from PIL import Image,ImageDraw,ImageOps,ImageChops,ImageFilter
D=Path(__file__).resolve().parent; O=D/'ダンスエンディング編';O.mkdir(exist_ok=True)
base=(D/'スマホ越し.py').read_text('utf-8-sig')
exec(base[base.index('old=D.parent'):base.index('def frame')])
src=(D/'本編.py').read_text('utf-8-sig')
exec(src[src.index('def hearts'):src.index('def phone')])
moves=(D/'乗っ取り.py').read_text('utf-8-sig')
exec(moves[:moves.index('recv=')]);exec(moves[moves.index('poses='):moves.index('def dance_shot')])
def run(a):subprocess.run([ff,'-v','error','-y',*map(str,a)],check=True)
F=24;R=24000;N=360
with wave.open(str(D/'音声.wav'),'rb') as a:
 a.setpos(round((69+2/3-4.5)*R));raw=a.readframes(14*R)
buf=bytearray(raw+bytes(2*R))
for at,hz,amp in [(13.87,587,5400),(13.91,740,3200),(13.95,880,2800)]:
 snd=array.array('h',(int(amp*math.exp(-7*i/R)*math.sin(math.tau*hz*i/R)*min(1,i/140)) for i in range(int(R*.84)))).tobytes()
 off=round(at*R)*2;buf[off:off+len(snd)]=audioop.add(buf[off:off+len(snd)],snd,2)
with wave.open(str(O/'エンディング.wav'),'wb') as a:a.setparams((1,2,R,0,'NONE',''));a.writeframes(buf)
seq=['heart','heart','squat','knee','lunge','spin','knee','finish','squat','lunge','star','finish','filter','knee','lunge','spin','squat','knee','spin','lunge','knee','squat','star','finish','spin','knee','star','finish']
def render(j):
 t=j/24;beat=t*2 if t<5.95 else 11.9+(t-5.95)*128/60
 i=min(27,int(beat));f=beat%1;p=math.sin(math.pi*f)
 k=seq[i] if t<13.76 else 'heart'
 im=ns['back']('normal',7).copy()
 # A fixed floor lane anchors the lateral steps. The camera pulls out from the winning tie.
 x=476+72*math.sin(beat*math.pi/6)*min(1,t)*max(0,min(1,(13.6-t)/1.2))
 jump=(49 if k=='star' else 18 if k=='knee' else 4 if k=='spin' else 0)*p
 dancer_at(im,k,x,424,f,(-1)**i*12*p,jump,.045*(1-p) if k!='heart' else 0,(-1 if i%4==3 else 1)*(.57+.43*abs(math.cos(math.pi*f))) if k=='spin' else 1)
 zoom=1+.75*(1-ease((t-.38)/.85))+.55*ease((t-13.45)/.56)
 im=ns['zoom'](im,zoom,.56,.44)
 if k=='heart' and t>13.75:hearts(im,t,12)
 if t<2:
  box(im,(22,20,197,58),'#293744');txt(im,109,39,'アンコール',20,'#fff6df')
 if .22<t<13.71:
  line='この声が　届くなら　こっちを見て' if t<5.75 else '目と目が合えば　君だけのステージ'
  cap=ns['caption'](line,'S');im.paste(cap,(0,0),cap)
 # A narrow credit roll leaves both the dancer and the lyric subtitles unobstructed.
 credits=[('歌','初音ミク'),('振付・ダンス','通りすがりのおじさん'),('衣装提供','本人のワイシャツ'),('応援','本人の影'),('ミクに投票した人','重音テト'),('特別出演','ネクタイ')]
 layer=Image.new('RGBA',(290,276));d=ImageDraw.Draw(layer)
 for index,(role,name) in enumerate(credits):
  y=round(264+106*index-t*57)
  if -70<y<276:
   for offset,label,size in [(0,role,16),(27,name,22)]:
    d.text((14,y+offset),label,font=ns['font'](size),fill='#fff8ec',stroke_width=2,stroke_fill='#49434b')
 alpha=layer.getchannel('A')
 for edge in range(14):
  for yy in (edge,275-edge):
   alpha.paste(alpha.crop((0,yy,290,yy+1)).point(lambda a:round(a*edge/14)),(0,yy))
 layer.putalpha(alpha);im.paste(layer,(18,102),layer)
 if t>14.06:
  ImageDraw.Draw(im).text((820,414),'おしまい',font=ns['font'](27),anchor='ra',fill='#fff9e6',stroke_width=2,stroke_fill='#344647')
 return im
enc=subprocess.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','864x486','-r','24','-i','-','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',str(O/'踊り.mp4')],stdin=subprocess.PIPE)
for j in range(N):
 frame=render(j);enc.stdin.write(frame.tobytes())
 if j==158:frame.resize((560,315)).save(O/'クレジット確認.jpg')
enc.stdin.close();assert enc.wait()==0
original=next((D/'スマホ越し編').glob('無職*.mp4'));out=O/'無職ミクの８番出口・ネクタイのアンコール.mp4'
run(['-i',original,'-i',O/'踊り.mp4','-i',O/'エンディング.wav','-filter_complex','[2:a]aformat=sample_rates=48000:channel_layouts=stereo[b];[0:v][0:a][1:v][b]concat=n=2:v=1:a=1[v][s]','-map','[v]','-map','[s]','-c:v','libx264','-threads','4','-preset','veryfast','-crf','16','-c:a','aac','-b:a','168k','-movflags','+faststart',out])
run(['-xerror','-i',out,'-f','null','-'])
run(['-sseof','-20','-i',out,'-c:v','libx264','-c:a','aac','-movflags','+faststart',O/'投票からエンディングへ.mp4'])


