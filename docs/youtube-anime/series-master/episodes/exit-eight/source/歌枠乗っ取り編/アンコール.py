from pathlib import Path
import sys,subprocess,math,io,wave,struct
from PIL import Image,ImageDraw,ImageFont
import imageio_ffmpeg
D=Path(__file__).resolve().parent; S=next(D.glob('無職*.mp4')); O=D/'アンコール投票版';O.mkdir(exist_ok=True);ff=imageio_ffmpeg.get_ffmpeg_exe()
def run(args):subprocess.run([ff,'-v','error','-y',*map(str,args)],check=True)
def font(n):return ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',n)
def source(t):
 b=subprocess.check_output([ff,'-v','error','-ss',str(t),'-i',str(S),'-frames:v','1','-f','image2pipe','-vcodec','png','-'])
 return Image.open(io.BytesIO(b)).convert('RGB')
hero=source(72).crop((205,35,650,372));man=source(84.1).crop((236,53,630,374))
N=114;w,h=864,486
enc=subprocess.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','864x486','-r','24','-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p',str(O/'投票.mp4')],stdin=subprocess.PIPE)
for j in range(N):
 t=j/24; im=Image.new('RGB',(w,h),'#20232b');d=ImageDraw.Draw(im)
 d.text((42,19),'● LIVE',font=font(18),fill='#ff808e');d.text((145,15),'無職ミクの配信　／　アンコール投票結果',font=font(24),fill='white')
 for idx,(x,pic,label,n,c) in enumerate([(44,hero,'ミクがもう一曲',1,'#83ddd1'),(446,man,'ネクタイをもう一回',79,'#ffa4ad')]):
  im.paste(pic.resize((372,232),Image.Resampling.LANCZOS),(x,72))
  d.text((x,312),label,font=font(25),fill='white')
  q=min(1,max(0,(t-.42)/.72));count=round(n*q)
  d.rounded_rectangle((x,364,x+365,378),7,fill='#444850')
  if count:d.rounded_rectangle((x,364,x+max(6,round(365*count/80)),378),6,fill=c)
  d.text((x+365,382),f'{count} 票',anchor='ra',font=font(27),fill=c)
 if t>2.05:d.text((46,436),'✓ 投票済み　重音テト',font=font(20),fill='#abc6c9')
 enc.stdin.write(im.tobytes())
enc.stdin.close();assert enc.wait()==0
with wave.open(str(O/'投票.wav'),'wb') as a:
 a.setparams((1,2,48000,0,'NONE','not compressed'));buf=bytearray()
 for i in range(N*2000):
  t=i/48000;val=0
  for at,hz in [(0.05,650),(.48,800),(.64,920),(.82,1020),(1.14,1390),(2.05,418)]:
   u=t-at
   if 0<=u<.18:val+=3400*math.sin(2*math.pi*hz*u)*math.exp(-u*29)*min(u*500,1)
  buf.extend(struct.pack('<h',int(val)))
 a.writeframes(buf)
out=O/'無職ミクの８番出口・アンコールは誰のもの.mp4'
run(['-i',S,'-i',O/'投票.mp4','-i',O/'投票.wav','-filter_complex','[0:a]atrim=duration=183.416667[a];[2:a]aformat=sample_rates=48000:channel_layouts=stereo[b];[0:v][a][1:v][b]concat=n=2:v=1:a=1[v][s]','-map','[v]','-map','[s]','-c:v','libx264','-preset','veryfast','-threads','4','-crf','16','-c:a','aac','-b:a','168k','-movflags','+faststart',out])
run(['-xerror','-i',out,'-f','null','-'])
run(['-ss','176','-i',out,'-c:v','libx264','-c:a','aac','-movflags','+faststart',O/'ラスト12秒.mp4'])
im.resize((432,243)).save(O/'確認.jpg')
