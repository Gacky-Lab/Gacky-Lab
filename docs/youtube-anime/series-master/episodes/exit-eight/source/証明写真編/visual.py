from pathlib import Path
import sys,json,math,subprocess
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageChops
import imageio_ffmpeg
D=Path(__file__).resolve().parent
W,H=864,486
F=16
rows=json.loads((D/'script.json').read_text('utf8'))
cuts=json.loads((D/'timing.json').read_text())
env=json.loads((D/'env.json').read_text())
def plate(name):
 return Image.open(D.parent/(name+'.png')).convert('RGB').resize((W,H),Image.Resampling.LANCZOS)
hall,stairs,hero=map(plate,['hall','stairs','song'])
@lru_cache(None)
def font(n):return ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',n)
def txt(d,xy,t,n,color='#23292a',anchor='mm'):
 d.text(xy,t,font=font(n),fill=color,anchor=anchor)
def zoom(im,z,cx=.52,cy=.55):
 w,h=int(W/z),int(H/z);x=int((W-w)*cx);y=int((H-h)*cy)
 return im.crop((x,y,x+w,y+h)).resize((W,H),Image.Resampling.BILINEAR)
atlas=Image.open(D.parent/'cast.png').convert('RGB').resize((1536,1024))
actors={}
for ind,key in enumerate(['M','T','E','back','man','side']):
 x=ind%3*512;y=ind//3*512
 part=atlas.crop((x,y,x+512,y+512));r,g,b=part.split()
 mask=ImageChops.subtract(ImageChops.darker(r,b),g).point(lambda v:255 if v<55 else max(0,255-(v-55)*4))
 part.putalpha(mask)
 for pose in range(4):
  im=part.copy();d=ImageDraw.Draw(im)
  if key in ('M','T','E'):
   mouth={'M':(292,218),'T':(247,218),'E':(226,218)}[key];mx,my=mouth
   if pose:d.ellipse((mx-8,my-1,mx+7,my+2+pose*2),fill='#935454',outline='#382e31',width=2)
  actors[key,pose]=im.crop(mask.getbbox())

def cut(sheet,box,key,mirror=False):
 part=sheet.crop(box).convert('RGB')
 red,green,blue=part.split()
 mask=ImageChops.subtract(ImageChops.darker(red,blue),green).point(lambda a:255 if a<48 else max(0,255-(a-48)*4))
 part.putalpha(mask);part=part.crop(mask.getbbox())
 if mirror:part=part.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
 for pose in range(4):actors[key,pose]=part
fig=Image.open(D.parent/'暴走サンダル編/commuter.png').resize((1536,1024))
cut(fig,(0,0,768,1024),'man')
cut(fig,(768,0,1536,1024),'man2')
sheet=Image.open(D.parent/'暴走サンダル編/gags.png').resize((1672,941))
for key,boxall in [('duck',(0,0,538,462)),('ride',(540,0,1152,462)),('redrun',(1154,0,1672,465)),('tealrun',(0,465,550,941)),('arrowleg',(553,470,1048,941)),('leeks',(1049,470,1672,941))]:
 cut(sheet,boxall,key,key=='arrowleg')



# Animate distal limbs on a single registered model. The face, silhouette of
# the head, employee card and briefcase retain the same pixel geometry.
def keyed(im):
 r,g,b=im.split()
 mask=ImageChops.subtract(ImageChops.darker(r,b),g).point(lambda x:255 if x<44 else max(0,255-6*(x-44)))
 im.putalpha(mask);return im
def legcycle(source,rects,prefix,trim):
 for tick in range(32):
  canvas=source.copy()
  for rect in rects:canvas.paste((0,0,0,0),rect)
  pieces=[]
  for side,(x0,y0,x1,y1) in enumerate(rects):
   limb=source.crop((x0,y0,x1,y1));w,h=limb.size
   phase=2*math.pi*tick/32+side*math.pi
   reach=math.sin(phase);lift=max(0,math.cos(phase))**2
   # Knee flexion lifts the swing foot; the planted heel takes weight.
   dy=h*(.06*reach-.20*lift);dx=w*(.07*reach)
   split=round(h*.54)
   mid=round(split+.32*dy);bottom=round(h+dy)
   leg=Image.new('RGBA',(w+12,h+round(.08*h)+4))
   leg.paste(limb.crop((0,0,w,split)).resize((w,max(1,mid)),Image.Resampling.BICUBIC),(6,0))
   foot=limb.crop((0,split,w,h)).resize((max(1,round(w*(1+.055*reach))),max(1,bottom-mid)),Image.Resampling.BICUBIC)
   leg.paste(foot,(round(6+dx),mid))
   pieces.append((reach,leg,(x0-6,y0)))
  for _,leg,xy in sorted(pieces,key=lambda z:z[0]):canvas.alpha_composite(leg,xy)
  img=canvas.crop(trim)
  for op in range(4):actors[prefix+str(tick),op]=img
person=Image.open(D.parent/'面接の列編/walk.png').convert('RGB').resize((1536,1024)).crop((0,0,384,512))
person=keyed(person);legcycle(person,[(138,284,192,500),(192,284,232,500)],'walk',(89,19,290,505))
for ix,key in [(0,'tracks'),(2,'suit')]:
 part=keyed(atlas.crop((ix*512,0,(ix+1)*512,512)))
 if ix==0:rects=[(231,377,286,504),(294,377,350,504)]
 else:rects=[(181,416,225,504),(227,416,272,504)]
 bbox=part.getchannel('A').getbbox()
 legcycle(part,rects,key,(bbox[0],bbox[1],bbox[2],506))
catch=Image.open(D.parent/'天井の給料日編/catch.png').convert('RGB')
cut(catch,(0,0,*catch.size),'catch')
running=Image.open(D.parent/'ツインテール改札編/run.png').convert('RGB')
rw,rh=running.size
for r,key in enumerate(('tealrun','redrun')):
 for c in range(4):
  cut(running,(round(c*rw/4),round(r*rh/2),round((c+1)*rw/4),round((r+1)*rh/2)),key+str(c))
board=Image.open(D.parent/'ツインテール改札編/gate.png').convert('RGB')
bw,bh=board.size
gates=[board.crop((i%2*bw//2+2,i//2*bh//2+2,(i%2+1)*bw//2-2,(i//2+1)*bh//2-2)).resize((W,H),Image.Resampling.LANCZOS) for i in range(4)]
# Isolate the thrown baguette for the later ID photo.
bread=gates[3].crop((710,80,844,180)).convert('RGBA')
mask=Image.new('L',bread.size);ImageDraw.Draw(mask).polygon([(13,92),(3,85),(8,65),(68,17),(109,3),(126,7),(124,22),(95,55),(46,87)],fill=255)
bread.putalpha(mask)
for pose in range(4):actors['bread',pose]=bread
@lru_cache(1024)
def sprite(k,h,p):
 a=actors[k,p];return a.resize((max(1,round(a.width*h/a.height)),h),Image.Resampling.LANCZOS)
def actor(im,k,x,y,h,p=0):
 if im.size==(W,H) and ground_scale and k in ('M','T','E','back','tracks','suit','man') and 258<y<480:
  h=(y-209)*(1.17 if k=='man' else 1.0)
 if k in ('suit','tracks'):k+=str(int(clock*31)%32)
 if k=='man':k='walk'+str(int(clock*29)%32)
 if k in ('tealrun','redrun'):k+=str(int(clock*9)%4)
 a=sprite(k,int(h),p);x=int(x);y=int(y)
 d=ImageDraw.Draw(im,'RGBA');d.ellipse((x-h*.17,y-4,x+h*.17,y+3),fill=(45,45,48,48))
 im.paste(a,(x-a.width//2,y-a.height),a)
heroes=[]
for pose in range(4):
 im=hero.copy()
 # Shrink each vertical slice of the mouth around its upper lip.
 for x in range(453,501):
  ys=[y for y in range(195,244) if (lambda c:c[0]>1.42*c[1] and c[1]<165)(hero.getpixel((x,y)))]
  if len(ys)<3:continue
  lo,hi=min(ys),max(ys);hh=max(1,round((hi-lo+1)*[.12,.40,.70,1][pose]))
  fill=hero.getpixel((x,hi+2));im.paste(fill,(x,lo,x+1,hi+1));im.paste(hero.crop((x,lo,x+1,hi+1)).resize((1,hh)),(x,lo))
 heroes.append(im)
@lru_cache(None)
def back(sc,num):
 im=(stairs if num==8 else hall).copy();d=ImageDraw.Draw(im)
 if num!=8:
  if sc!='arrow':txt(d,(137,170),'→' if sc!='poster' else '求人',35)
  if sc=='poster':txt(d,(138,202),'時給 →１本',13)
 d.line((385,0,385,26),fill='#575963',width=4);d.line((596,0,596,26),fill='#575963',width=4)
 d.rounded_rectangle((360,24,620,87),4,fill='#24282a')
 d.rectangle((365,29,615,82),fill='#ffdc48')
 txt(d,(487,54),str(num)+'　出口　↑',32)
 return im
def card(im,head,body,foot):
 d=ImageDraw.Draw(im);d.rounded_rectangle((246,117,620,329),14,fill='#fefbf0',outline='#4f6275',width=5)
 d.rectangle((251,140,615,184),fill='#346777');txt(d,(432,161),head,20,'white')
 txt(d,(432,226),body,29);txt(d,(432,284),foot,17)
def caption(text,role):
 over=Image.new('RGBA',(W,H));d=ImageDraw.Draw(over)
 size=23
 while font(size).getlength(text)>733:size-=1
 d.rounded_rectangle((18,424,846,476),12,fill=(255,251,242,220))
 d.rounded_rectangle((24,430,92,470),9,fill='#ae586a' if role=='T' else '#218383')
 txt(d,(58,451),'テト' if role=='T' else '♪ ミク' if role=='S' else 'ミク',16,'white');txt(d,(106,450),text,size,anchor='lm')
 return over
def frame(i,j,n,start):
 global clock,ground_scale
 clock=(start+j)/F
 num,sc,r,cap,k=rows[i];u=j/max(1,n-1);t=(j+start)/F;p=min(3,round(env[int(start+j)]*3.5));s=math.sin
 i=i if i<45 else i-3 if i>=48 else -10
 if sc=='hero':return zoom(heroes[p],1+.05*u,.55,.45)
 im=back(sc,num).copy()
 ground_scale=sc in ('twin','normal','chase','turn','feet','hush','next','song','reset','squeak','poster','stairs','hire','last')

 # Commuter keeps the same walking speed even when the foreground goes wild.
 # Distances on each continuous walk are clocked across dialogue boundaries.
 def approach(first,last):
  a0=cuts[first][1]/F;end=(cuts[last][1]+cuts[last][2])/F
  q=max(0,min(1,(t-a0)/(end-a0)))
  depth=1/(1/91+(1/205-1/91)*q)
  return 628-depth*.12,209+depth
 if i in (28,29):
  # Rotate the commuter around the contact point of his shoes as the path
  # bends onto the right wall, then traverses the ceiling.
  elapsed=t-cuts[28][1]/F
  q=min(1,max(0,(elapsed-1.00)/3.35))
  angle=180*q;ang=math.radians(angle)
  footx=708+83*math.sin(ang);footy=195+112*math.cos(ang)
  h=134
  leg=sprite('walk'+str(int(clock*27)%32),h,0)
  centre=(round(footx+h*.5*math.sin(ang)),round(footy-h*.5*math.cos(ang)))
  # Positive screen rotation turns the body left of a right-hand wall.
  centre=(round(footx-h*.5*math.sin(ang)),centre[1])
  # Feet at bottom point down in the original pose; rotate counterclockwise
  # so they point toward the right wall halfway through the turn.
  rot=leg.rotate(angle,Image.Resampling.BICUBIC,expand=True)
  if q==1:centre=(centre[0]-int(min(2.2,max(0,elapsed-4.35))*19),centre[1])
  im.paste(rot,(centre[0]-rot.width//2,centre[1]-rot.height//2),rot)
  actor(im,'T',264,422,210,p if r=='T' else 0)
  if i==28 or u<.16:actor(im,'M',447,422,213,p if r=='M' else 0)
  else:
   # Face width matched to the standing model at this ground position.
   actor(im,'catch',525,421,158)
   for k0 in range(3):
    v0=((elapsed-4.4)*1.25-k0*.31)%1
    xx=(1-v0)*centre[0]+v0*578;yy=centre[1]+38+(357-centre[1]-38)*v0*v0
    dd=ImageDraw.Draw(im);dd.ellipse((xx-5,yy-2,xx+5,yy+2),fill='#e7be5b',outline='#73582a')
  return im
 if i in (10,11,12,13):
  dd=ImageDraw.Draw(im)
  dd.rectangle((93,131,181,239),fill='#fff7db');txt(dd,(137,154),'求人',25);txt(dd,(137,191),'１名',26)
  phase={10:0,11:1,12:2,13:3}[i]+min(u,1)
  rush=min(1,(phase/1.65)**2)
  retreat=max(0,min(1,(phase-3.18)/.72))
  for zrow in range(7,-1,-1):
   for lane in range(-3,4):
    if lane or zrow:
     if phase<.32+.035*(zrow+abs(lane)*2):continue
    hh=(65+215*rush)/(1+zrow*.29)
    hh*=1-.85*retreat
    xx=627-hh*.21+lane*hh*.43
    yy=209+hh/1.17
    actor(im,'walk'+str(int(clock*29+lane*5+zrow*7)%32),xx,yy,round(hh))
  actor(im,'T',164,439,220,p if r=='T' else 0)
  if i<13:actor(im,'M',329,441,242,p if r=='M' else 0)
  else:actor(im,'back',329+264*retreat,440-156*retreat-3*abs(s(t*8)),242-146*retreat)
  if i>=12:
   dd.line((208,294,208,388),fill='#8a6344',width=7)
   dd.rounded_rectangle((105,249,311,302),6,fill='#fff5b9',outline='#26282b',width=3)
   txt(dd,(208,276),'最後尾　↓' if i==12 or u<.18 else '↑　最後尾',24)
  return im
 if i==8:
  xx,yy=approach(7,9)
  actor(im,'man',xx,yy,1)
  actor(im,'M',211,445,240,p)
  return zoom(im,1+.045*u,.69,.29)
 if i in (14,15,16,17):
  xx,yy=approach(14,17);actor(im,'man',xx,yy,(yy-209)*1.17)
  if i==14:
   actor(im,'M',245,431,260,p);actor(im,'T',444,420,235)
   actor(im,'duck',665-22*u,351+6*u,19+10*u)
  elif i==15:
   actor(im,'T',385-53*u,422,242,p);actor(im,'M',183-24*u,435,235)
   rush=u*u
   actor(im,'duck',654-164*rush,367+70*rush,37+158*rush)
  elif i==16:
   actor(im,'redrun',243-235*u,416-abs(10*s(t*10)),201)
   if u<.53:
    leap=min(1,u/.53)
    actor(im,'duck',588-170*leap,411,158)
    actor(im,'tealrun',375+49*leap,401-74*math.sin(leap*math.pi)-76*leap,168-32*leap)
   else:
    actor(im,'ride',418-85*(u-.53),410-3*abs(s(t*10)),235)
  else:
   actor(im,'redrun',226-245*u,414-abs(10*s(t*10)),202)
   actor(im,'ride',545-515*u,413-abs(5*s(t*9)),246)
  return im
 if i in (25,26,27):
  index=(0 if u<.54 else 1) if i==25 else 1 if i==26 else 2 if u<.47 else 3
  gate=gates[index].copy()
  if index==3:
   beat=(u-.47)/.53
   # A short impact, then two separate leg kicks with waist held still.
   leg=gate.crop((389,330,678,426))
   boxes=[]
   for a0,b0 in ((0,144),(144,289)):
    off=round(math.sin(beat*math.pi*9+(0 if a0==0 else math.pi))*7*max(0,1-beat))
    boxes.append(((a0,0,b0,96),(a0,0,a0-off,96,b0-off,96,b0,0)))
   gate.paste(leg.transform(leg.size,Image.Transform.MESH,boxes,Image.Resampling.BICUBIC),(389,330))
   return zoom(gate,1.025+.045*math.exp(-beat*6),.65,.46)
  return zoom(gate,1.015+.028*u,.55 if index!=1 else .37,.49)
 if i in (36,37):
  a=min(1,u*2.5) if i==36 else 1
  for q in range(3):
   actor(im,'leeks',535+110*q,358+(1-a)*210-abs(9*s(t*8+q)),132+q*15)
  actor(im,'M' if i==36 else 'tealrun',260-85*(u if i==37 else 0),427,253,p if i==36 else 0)
  actor(im,'T' if i==36 else 'redrun',447-110*(u if i==37 else 0),429,209)
  return im

 if sc=='print' and j>=n-40:
  prog=(j-n+40)/40
  im=back('stairs',8).copy()
  actor(im,'E',544,426,218)
  if prog<.32:actor(im,'T',332,433,218)
  else:actor(im,'redrun',332-338*min(1,(prog-.32)/.55),433-6*abs(s(t*10)),196)
  dd=ImageDraw.Draw(im)
  dd.rounded_rectangle((65,112,308,161),8,fill='#fff5ce',outline='#375049',width=3)
  txt(dd,(187,137),'制服試着中' if prog<.69 else '合格　１人引き返した',18)
  return im
 if sc in ('booth','timer','print'):
  # The ID booth uses the same fluorescent station wall; the camera is Teto's phone.
  im=Image.new('RGB',(W,H),'#ddedf0')
  for xx in range(0,W,65):ImageDraw.Draw(im).line((xx,0,xx,H),fill='#c1d0d3',width=2)
  for yy in range(0,H,51):ImageDraw.Draw(im).line((0,yy,W,yy),fill='#c1d0d3',width=2)
  q=0 if sc=='booth' else u if sc=='timer' else 1
  actor(im,'man',825-250*min(1,q*2),720,601)
  if q>.39:actor(im,'bread',-70+376*min(1,(q-.39)*2.8),270-56*math.sin(q*math.pi),86)
  if q>.58:actor(im,'duck',790-152*min(1,(q-.58)*4),427,138)
  actor(im,'M',407,549,402)
  dd=ImageDraw.Draw(im)
  if sc!='print':
   for x,y,sx,sy in [(180,71,1,1),(697,71,-1,1),(180,397,1,-1),(697,397,-1,-1)]:
    dd.line((x+sx*38,y,x,y,x,y+sy*38),fill='white',width=5)
   txt(dd,(436,65),'証明写真　１名',21)
   if sc=='timer':txt(dd,(432,110),str(max(1,3-int(u*3))),33)
  else:
   snap=im.crop((186,73,705,412)).resize((485,311),Image.Resampling.LANCZOS)
   im=back('offer',8).copy();dd=ImageDraw.Draw(im);dy=int(43*max(0,1-u*4))
   dd.rectangle((168,85+dy,695,421+dy),fill='#fffefa',outline='#b9bfc2',width=2)
   im.paste(snap,(188,96+dy))
   if j<3:im=Image.blend(im,Image.new('RGB',(W,H),'white'),1-j/3)
  return im
 if sc=='phone':
  actor(im,'E',174,432,282);actor(im,'T',707,430,248,p)
  dd=ImageDraw.Draw(im);dd.rounded_rectangle((266,86,583,416),24,fill='#303841')
  dd.rounded_rectangle((276,98,573,405),14,fill='#edf1ed')
  txt(dd,(424,121),'お母さん',19)
  pic=stairs.resize((155,110)).copy();actor(pic,'E',79,109,104)
  im.paste(pic,(401,142));txt(dd,(455,275),'ミク初出勤！',17)
  if j>=n-41:
   dd.rounded_rectangle((284,309,555,369),12,fill='#fffdf9')
   txt(dd,(419,339),'これ、どのアプリ？',21)
  return im
 if sc=='squeak':
  ground=zoom(hall,2.5,.85,1)
  a=sprite('man',645,0);lo=a.crop((0,a.height-202,a.width,a.height))
  ground.paste(lo,(355,171+round(4*s(t*12))),lo)
  return ground
 if sc=='turn':
  actor(im,'T',425-45*u,345+73*u-abs(5*s(t*9)),164+74*u,p if r=='T' else 0)
  actor(im,'tracks',552-8*u,353+78*u,183+100*u)
  return zoom(im,1+.06*u,.45,.50)
 if sc=='rule' and i!=5:
  actor(im,'M' if i==4 else 'T',502,426,268);actor(im,'T' if i==4 else 'M',276,433,287,p);return im
 if sc=='rule':
  d=ImageDraw.Draw(im);d.rounded_rectangle((47,121,436,335),6,fill='#fffdf3',outline='#303333',width=4)
  for y,line in enumerate(['地下通路のご案内','異変があれば　引き返す','異変がなければ　進む','８番が地上出口です']):
   txt(d,(237,152+48*y),line,21 if y else 24)
  actor(im,r,638,433,278,p)
 elif sc in ('badge','offer','reveal'):
  actor(im,'E',140,417,282);actor(im,'T' if r=='T' else 'M',735,445,269,p)
  if sc=='badge':card(im,'地下通路管理室','拾得物はこちらへ','表面に顔写真があります')
  elif sc=='offer':card(im,'急募　異変役','通路を一往復' if i==41 else 'スーツで人が引き返す方','制服貸与　／　履歴書不要')
  else:card(im,'地下通路管理室','異変役　初音ミク','代役募集中　／　明日から')
 elif sc=='chase' or sc=='turn':
  xx,yy=approach(0,2) if i==2 else approach(20,24)
  actor(im,'suit',xx,yy,1)
  actor(im,'back',225+140*u,427-30*u-abs(3*s(t*10)),218-30*u)
 elif sc in ('twin','normal','feet','hush','next','stairs','song','arrow','reset','poster','hire','last','squeak'):
  passing='E' if sc in ('twin','next') or i==38 else 'man'
  if sc in ('twin','normal','feet','hush','squeak','next') or i==38:
   group=next(((lo,hi) for lo,hi in [(0,2),(7,9),(18,19),(20,24),(30,34),(46,47)] if lo<=i<=hi),(i,i))
   # Story IDs after the photo booth are shifted by three in the actual edit.
   lo,hi=group;offset=3 if lo>=46 else 0
   xx,yy=approach(lo+offset,hi+offset)
   actor(im,'suit' if passing=='E' else 'man',xx,yy,1)
  if sc=='squeak':
   # Feet take over the frame so the sound lands on the shoe.
   a=sprite('man',660,0);lo=a.crop((0,a.height-185,a.width,a.height));im.paste(lo,(345,185+round(3*s(t*8))),lo)
  if sc=='next':
   actor(im,'T',205,443,310,p)
  elif sc=='last':
   actor(im,'E',446,446,345,p)
  elif sc=='reset' and i==48:
   actor(im,'T',445,444,300,p)
  else:
   mx=212+(48*u if sc=='arrow' else 0)
   actor(im,'M',mx,426+2*s(t*3),296 if r!='T' else 253,p if r!='T' else 0)
   actor(im,'T',411 if sc!='stairs' else 576,432+2*s(t*2),262 if r=='T' else 211,p if r=='T' else 0)
   if sc=='arrow':
    follow=.5-.5*math.cos(u*math.pi)
    txt(ImageDraw.Draw(im),(137+follow*145,170+follow*75),'→',45,'#28292c')
  if sc=='hire':
   d=ImageDraw.Draw(im);d.rounded_rectangle((509,151,757,222),6,fill='#ffdd66');txt(d,(633,185),'異変役　採用',25)
  if sc=='next':txt(ImageDraw.Draw(im),(129,75),'翌朝',25)
  if sc=='song':
   d=ImageDraw.Draw(im);txt(d,(338,161+4*s(t*3)),'♪',30,'#117b80')
 if sc in ('feet','squeak'):return zoom(im,1.07+.07*u,.88,.67)
 if (i<=2 or i==38) and sc in ('twin','chase','stairs'):
  dd=ImageDraw.Draw(im);dd.rounded_rectangle((22,60,233,98),4,fill='#f6f0d6',outline='#4e504e',width=2)
  txt(dd,(127,79),'８番出口　証明写真　↑',15)
 if i in (3,48) and j<8:
  dd=ImageDraw.Draw(im);dd.rectangle((365,29,615,82),fill='#ffdc48')
  txt(dd,(487,54),'７　出口　↑',32)
 if sc in ('turn','chase'):return zoom(im,1.025+.05*u,.72,.59)
 return zoom(im,1.012+(.045 if i%2 else .02)*u,.22 if r=='M' else .64,.51)
ff=imageio_ffmpeg.get_ffmpeg_exe()
