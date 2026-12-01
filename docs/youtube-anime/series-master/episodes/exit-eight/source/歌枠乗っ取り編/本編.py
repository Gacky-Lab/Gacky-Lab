from pathlib import Path
import sys,math,array,audioop,wave,re,subprocess,io
from functools import lru_cache
from PIL import Image,ImageDraw,ImageChops,ImageOps,ImageFilter
D=Path(__file__).resolve().parent;old=D.parent/'証明写真編';live=D.parent/'実況配信編'
ns={'__file__':str(old/'visual.py')};exec((old/'visual.py').read_text('utf-8-sig').split('proc=subprocess.Popen')[0],ns)
import json
ff=ns['ff']; F=24;R=24000;S=1000;W,H=864,486
plan=json.loads((D/'字幕タイムライン.json').read_text('utf8'))
with wave.open(str(D/'音声.wav'),'rb') as wav:audio=wav.readframes(wav.getnframes())
total=len(audio)//2000
prev=(D.parent/'悲鳴即終了編/本編.py').read_text('utf8')
exec(prev[:prev.index('@lru_cache(1024)')])
badge=Image.open(live/'配信表示.png').convert('RGBA')
@lru_cache(None)
def caption(role,cap):return ns['caption'](cap,role)
# Register the matching photo poses by their feet. Extra headroom is preserved only in the broadcast close-up.
def atlas(file,keys,bounds):
 im=Image.open(D/file).convert('RGB')
 for k,(x0,x1) in zip(keys,bounds):
  a=im.crop((round(im.width*x0/720),0,round(im.width*x1/720),im.height))
  r,g,b=a.split();mask=ImageChops.subtract(ImageChops.darker(r,b),g).point(lambda v:255 if v<42 else max(0,255-5*(v-42)));a.putalpha(mask);a=a.crop(mask.getbbox())
  for p in range(4):ns['actors'][k,p]=a
atlas('おじさん.png',['plain','filter','heart'],[(0,236),(238,479),(480,720)])
atlas('ミク.png',['point','cheeks','beg'],[(0,218),(220,450),(451,720)])
# Composite the same man's exposed head above the tie-adjusting pose, with one continuous arm silhouette.
art=Image.open(D/'おじさん.png').convert('RGBA').resize((1440,480),Image.Resampling.LANCZOS)
tie=art.crop((2*535,0,2*665,480))
poly=[(600,31),(615,33),(629,39),(639,50),(645,70),(644,84),(633,91),(629,103),(625,170),(627,236),(571,236),(574,168),(572,102),(567,91),(553,85),(552,75),(559,52),(570,40),(584,34)]
mk=Image.new('L',tie.size);ImageDraw.Draw(mk).polygon([((x-535)*2,y*2) for x,y in poly],fill=255)
r,g,b,_=tie.split();color=ImageChops.subtract(ImageChops.darker(r,b),g).point(lambda c:255 if c<42 else max(0,255-(c-42)*5));teal=ImageChops.subtract(g,r).point(lambda v:255 if v<27 else max(0,255-(v-27)*13));tie.putalpha(ImageChops.multiply(mk,ImageChops.multiply(color,teal)))
head=art.crop((2*102,0,2*137,2*37));r,g,b,_=head.split();head.putalpha(ImageChops.subtract(ImageChops.darker(r,b),g).point(lambda c:255 if c<42 else max(0,255-(c-42)*5)))
tie.alpha_composite(head,(2*(582-535),0));tie=tie.crop(tie.getchannel('A').getbbox())
for op in range(4):ns['actors']['tieplain',op]=tie
def station(num=7):return ns['back']('stairs' if num==8 else 'normal',num).copy()
def film(im,num=7,viewers=None):
 if viewers is None:
  box(im,(16,13,152,47),'#fff5dd','#71685c');txt(im,84,30,'通路の様子',16);return
 im.paste(badge,(16,14),badge);box(im,(113,14,244,47),'#2d3d43','#687c7f');txt(im,179,30,f'視聴中　{viewers}',15,'#fff8ea')
def message(im,msg,who='コメント',y=354):
 ww=min(520,round(ns['font'](17).getlength(msg))+102)
 box(im,(19,y,19+ww,y+46),'#f6faf3','#608a84')
 txt(im,33,y+23,who,13,'#467b76','lm');txt(im,103,y+23,msg,17,'#283332','lm')
def focus(im,x,y,w,h,col='#51f4c1'):
 d=ImageDraw.Draw(im);s=12
 for a,b,dx,dy in [(x-w/2,y-h/2,1,1),(x+w/2,y-h/2,-1,1),(x-w/2,y+h/2,1,-1),(x+w/2,y+h/2,-1,-1)]:
  d.line((a+s*dx,b,a,b,a,b+s*dy),fill=col,width=3)
def clerk(im,k,cx,face_y,height,angle=0):
 a=ns['sprite'](k,round(height),0)
 if angle:a=a.rotate(angle,Image.Resampling.BICUBIC,expand=True)
 x=round(cx-a.width/2);y=round(face_y-height*.075);im.paste(a,(x,y),a)
def feed(k,zoom=1,num=7,shift=0):
 im=station(num).filter(ImageFilter.GaussianBlur(2));h=round(600*zoom);xx=445+shift;fy=141
 clerk(im,k,xx,fy,h);focus(im,xx,fy,h*.20,h*.22);return im
def hearts(im,t,n):
 for i in range(n):
  q=(t*.55+i*.213)%1;x=766+33*math.sin(q*4+i*.7);y=367-q*260
  txt(im,x,y,'♥',16+(i%4)*4,['#e05275','#fa8dab','#c65d9c'][i%3])
def phone(im,x,y,w,kind='filter'):
 h=round(w*.66);box(im,(x,y,x+w,y+h),'#283336','#53595b',15)
 screen=feed(kind) if kind!='miku' else station(8)
 if kind=='miku':doll(screen,'M',432,525,366)
 im.paste(screen.resize((w-16,h-16),Image.Resampling.LANCZOS),(x+8,y+8))
def shadow(im,x,y,h,phase,vigour=1):
 # The dancing silhouette is projected onto the floor and is attached to the shoes.
 layer=Image.new('RGBA',im.size);d=ImageDraw.Draw(layer);s=math.sin(phase);c=math.cos(phase)
 def pt(a,b):return (x+a*h+b*h*.81,y+b*h*.40)
 def chain(ps,sz,colour):
  pts=[pt(*p) for p in ps];ww=max(2,int(h*sz));d.line(pts,fill=colour,width=ww,joint='curve')
  for xx,yy in pts:
   rr=ww/2;d.ellipse((xx-rr,yy-rr,xx+rr,yy+rr),fill=colour)
 ink=(43,40,54,182)
 chain([(-.10,0),(-.09,.29),(.03,.52),(.06,.88)],.13,ink);chain([(.1,0),(.18,.27),(.03,.52)],.1,ink)
 xx,yy=pt(.08,.99);d.ellipse((xx-.09*h,yy-.07*h,xx+.09*h,yy+.07*h),fill=ink)
 for side in (-1,1):
  end=(side*(.34+.12*s),.93+.31*side*c*vigour)
  chain([(.05,.78),(side*.27,.74+.1*s),end],.065,ink)
  chain([end,(end[0]+side*.17,end[1]+.26)],.052,('#5bede5' if side==1 else '#fa9bbe'))
 im.paste(layer,(0,0),layer)
@lru_cache(None)
def stream_tag():return badge
def actuality(im):film(im)
def modal(im,x,y,sz):
 d=ImageDraw.Draw(im);d.rounded_rectangle((x,y,x+sz,y+sz*.7),9,fill='#f0f2e3',outline='#748688',width=3)
 d.line((x+3,y+2,x+sz*.37,y+sz*.35,x+sz*.75,y+sz*.04),fill='#9db9b4',width=3)
exec((D/"演出.py").read_text("utf-8-sig"),globals());exec((D/'自分推し.py').read_text('utf-8-sig'),globals())
exec((D/'乗っ取り.py').read_text('utf-8-sig'),globals())
def make(key,j,n,role,amp):
 u=j/max(1,n-1);tm=j/F;s=math.sin;p=math.pi
 pm=min(3,round(amp*3.4)) if role in ('M','S') else 0;pt=min(3,round(amp*3.4)) if role=='T' else 0
 global current_number
 current_number=6 if key in ('名乗り','カメラ裏','スマホ','普通の通路') else 7
 im=station()
 def real(mx=377,tx=208,kind='M',ox=603):
  doll(im,'T',tx,422,200,pt);doll(im,kind,mx,426,211,pm if kind=='M' else 0);clerk(im,'plain',ox,221,185)
 if key=='普通の通路':
  im=ordinary_pass(u,tm);actuality(im)
 elif key=='乗っ取り':im=dance_shot(j,n,amp)
 elif key=='ソロ':im=exchange(tm);actuality(im)
 elif key=='決断':im=aftermath(tm,pm);actuality(im)
 elif key in ('名乗り','コメント','ミュート勢','口だけ','指ハート','定時'):
  k='heart' if key in ('指ハート','定時') else 'filter'
  im=feed(k,1+.13*ease(u),shift=4*s(tm*2))
  v={'名乗り':8,'コメント':12,'口だけ':26,'ミュート勢':33,'指ハート':80,'定時':80}[key];film(im,viewers=v)
  if key=='名乗り' and u>.55:message(im,'声はミクなのに')
  if key=='コメント':message(im,'おじさん、今日もお勤めご苦労さまです')
  if key=='ミュート勢':message(im,'電車なので音なしで見てます')
  if key=='口だけ':message(im,'沁みる……');hearts(im,tm,4)
  if key=='指ハート':
   if u>.54:im=ns['zoom'](im,1+.29*ease((u-.54)/.23),.55,.45);film(im,viewers=v)
   hearts(im,tm,14);message(im,'その指ハート、保存した' if u<.69 else '待ち受けにしました')
  if key=='定時':hearts(im,tm,12);message(im,'定時公演たすかる')
 elif key in ('カメラ裏','スマホ','指差し','お願い','遮蔽','舞台裏','マイク'):
  real(kind='point' if key=='指差し' else 'M')
  if key=='カメラ裏':im=approach(u,tm,pt)
  if key=='スマホ':im=demonstrate(u)
  if key=='舞台裏':
   im=station();clerk(im,'tieplain',489,108,574)
   doll(im,'point',203,427,202)
  if key in ('お願い','遮蔽'):
   im=wipe_scene(key,u,tm,pm,pt)
  if key=='マイク':
   im=mic_scene(u,tm,amp,pt)
  actuality(im)
 elif key in ('タップ','ぼかし','寄せる'):
  im=station();keym='point' if key=='タップ' else 'cheeks'
  h=255+100*ease(u);m=ns['sprite'](keym,round(h),0)
  if key=='ぼかし' or key=='タップ' and u>.62:m=m.filter(ImageFilter.GaussianBlur(7))
  im.paste(m,(round(250-m.width/2),round(438-h)),m)
  clerk(im,'filter' if key!='寄せる' else 'plain',626,180,242)
  if key!='寄せる':
   focus(im,245 if key=='タップ' and u<.61 else 626,207 if key=='タップ' and u<.61 else 181,79,81);film(im,viewers=12)
  else:actuality(im)
 elif key=='歌':
  if u<.10:im=mic_scene(u,tm,amp,pt)
  else:im=ns['zoom'](singposes[viseme(j)],1.015+.115*ease((u-.10)/.9),.55,.42)
  if u<.87:actuality(im)
  else:
   v=ease((u-.87)/.13);offset=round(v*W)
   two=Image.new('RGB',(2*W,H));two.paste(im,(0,0));two.paste(dance_shot(0,192,0),(W,0))
   im=two.crop((offset,0,offset+W,H))
   if v<.95:film(im,viewers=12);focus(im,443+40*math.sin(v*math.pi),177,104,110)
 elif key in ('床','手元','影','ソロ','決断','反転'):
  if key=='手元':
   clerk(im,'plain',458,56,443);focus(im,458,260,191,98,'#fff1a3')
  else:
   if key=='反転':
    im=retreat(u,tm)
   else:doll(im,'T',199,424,196,pt);doll(im,'point' if key=='床' else 'M',374,425,211,pm)
   # Give the physical person and the unruly shadow nonoverlapping silhouettes.
   if key!='反転':
    clerk(im,'plain',550,157,201)
    rising=ease((u-.16)/.61) if key=='影' else 1 if key in ('ソロ','決断') else 0
    reveal=ease((u-.07)/.21) if key=='ソロ' else 1 if key=='決断' else 0
    renegade(im,550,344,tm,rising,reveal)
   if key=='影':im=ns['zoom'](im,1.04+.18*ease(u),.85,.68)
   if key=='ソロ':im=ns['zoom'](im,1.17+.10*ease(u),.80,.48)
  actuality(im)
 elif key in ('八番','退勤','一人','追う','終幕'):
  im=station(8)
  if key in ('追う','终幕','終幕'):im=pursuit(key,u,tm,pt)
  else:
   doll(im,'T',244,433,211,pt);doll(im,'M',437,432,218,pm)
   if key in ('八番','退勤'):
    q=ease(u) if key=='退勤' else 0;fy=386+196*q;hx=563+(fy-386)*.59
    pavement_actor(im,'plainwalk',hx,fy,(fy-214)*1.31,tm if key=='退勤' else 0)
   if key=='一人':
    off=.47<u<.77
    if off:box(im,(158,250,280,332),'#252c32');txt(im,219,291,'退出',17,'white')
    else:phone(im,158,250,122,'miku')
    box(im,(326,123,557,191),'#29383e');txt(im,442,158,'視聴中　０人' if off else '視聴中　１人',24,'#fff4dc')
    if u>=.77:message(im,'ただいま','テト')
  actuality(im)
 elif key in ('復帰','無言','時刻表'):
  im=station(8).filter(ImageFilter.GaussianBlur(2))
  doll(im,'M' if key!='時刻表' else 'point',432,525,366,pm);focus(im,442,282,134,112)
  v=80-round(74*ease(u)) if key=='復帰' else max(1,6-round(5*ease(u*1.25))) if key=='無言' else 1;film(im,viewers=v)
  if key=='復帰' and u>.55:message(im,'おじさん帰った？')
  if key=='時刻表':message(im,'次の出勤、何時ですか？','退室前')
 return im
# The audience hears the accepted VTuber greeting verbatim; the tracking mistake happens mid-sentence.
intro=live/'現地実況の挨拶.mp4'
def run(opts):subprocess.run([ff,'-v','error','-y',*opts],check=True)
out=D/'無職ミクの８番出口、歌ってるのは私なのに.mp4'
vid=D/'映像.mp4';enc=subprocess.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','864x486','-r','24','-i','-','-c:v','libx264','-threads','4','-crf','17','-preset','veryfast','-pix_fmt','yuv420p',str(vid)],stdin=subprocess.PIPE)
read=subprocess.Popen([ff,'-v','error','-i',str(intro),'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
for j in range(108):
 buf=read.stdout.read(W*H*3);assert len(buf)==W*H*3
 im=Image.frombytes('RGB',(W,H),buf);im.paste(ns['back']('normal',6).crop((360,24,621,88)),(360,24))
 if j>=46:
  im=feed('filter',.98+.06*ease((j-46)/62));film(im,viewers=8)
  c=caption('M','異変を見つけたら、すぐ戻ります。');im.paste(c,(0,0),c)
 enc.stdin.write(im.tobytes())
read.stdout.close();assert read.wait()==0
for key,n,st,events in plan:
 for j in range(n):
  role,cap=next(((r,c) for a,b,r,c in events if a<=j<b),(None,None));pos=(st+j)*2000;amp=min(1,audioop.rms(audio[pos:pos+2000],2)/3500)
  im=make(key,j,n,role,amp)
  if cap:
   if key=='ソロ':cap='待って、そのうちわ……' if j/F<2.5 else '推し、自分かい！'
   c=caption(role,cap);im.paste(c,(0,0),c)
  enc.stdin.write(im.tobytes())
enc.stdin.close();assert enc.wait()==0
run(['-i',str(vid),'-i',str(live/'実況挨拶.wav'),'-i',str(D/'音声.wav'),'-filter_complex','[1:a][2:a]concat=n=2:v=0:a=1[a]','-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','168k','-ar','48000','-ac','2','-movflags','+faststart',str(out)])
run(['-xerror','-i',str(out),'-f','null','-']);run(['-i',str(out),'-t','28','-c:v','libx264','-crf','17','-c:a','aac','-movflags','+faststart',str(D/'冒頭28秒.mp4')])
from json import dumps
(D/'編集点.json').write_text(dumps({key:[4.5+st/F,n/F] for key,n,st,_ in plan},ensure_ascii=False),'utf-8')
print(total/F+4.5,out)
