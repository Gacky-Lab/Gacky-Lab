# Each walking lane is projected from the back corner towards a measured floor point.
def gait(key,name,y0):
 a=ns['actors'][key,0];a=a.resize((round(290*a.width/a.height),290),Image.Resampling.LANCZOS)
 w,h=a.size;m=w//2
 ns['legcycle'](a,[(0,round(h*y0),m,h),(m,round(h*y0),w,h)],name,(0,0,w,h))
atlas('背面歩行.png',['rearM','rearT','rearMan'],[(0,237),(242,475),(481,720)])
for key,name,y0 in [('T','frontT',.77),('rearM','outM',.78),('rearT','outT',.76),('rearMan','outMan',.63),('plain','plainwalk',.64)]:
 gait(key,name,y0)
def pavement_actor(im,key,x,y,h,t):
 h=max(10,h);stride=int(t*29)%32
 doll(im,key+str(stride),x,y-1.1*abs(math.sin(stride*math.pi/16)),h)
def lane(im,key,nearx,y,t,tall=1):
 # Yellow strip heads towards x=620 at y=273; its projected extension meets the horizon near x=681.
 depth=y-207;x=681+(nearx-681)*depth/(457-207)
 pavement_actor(im,key,x,y,depth*tall,t)
def depth_at(a,b,q):
 return 207+1/((1-q)/(a-207)+q/(b-207))
def approach(u,t,pt):
 im=station();q=ease(min(1,u/.77));fy=depth_at(283,367,q)
 lane(im,'plainwalk',521,fy,t if u<.78 else 4.6,1.28)
 doll(im,'T',216,424,209,pt);doll(im,'M',375,426,212)
 return im
def retreat(u,t):
 if u<.45:
  im=station();q=ease(u/.45)
  clerk(im,'plain',550,157,201);shadow_fan(im,(632,377),1,False);fan_at(im,(632,377),16,95)
  lane(im,'tracks',340,depth_at(422,530,q),t,1.01)
  lane(im,'frontT',190,depth_at(420,519,q),t+.28,.99)
  return im
 im=station();q=ease((u-.45)/.55)
 lane(im,'outM',330,depth_at(455,317,q),t*1.17)
 lane(im,'outT',505,depth_at(443,310,q),t*1.17+.35)
 return im
def pursuit(key,u,t,pt):
 if key=='追う' and u<.47:
  im=station(8);q=ease(u/.47);doll(im,'T',239,431,209,pt)
  fy=433+154*q;doll(im,'tracks'+str(int(t*35)%32),434+(fy-433)*.10,fy,fy-214)
  return im
 im=station()
 q=ease((u-.47)/.53)*.56 if key=='追う' else .56+.44*ease(u)
 fy=depth_at(456,287,q);my=depth_at(347,274,q)
 lane(im,'outMan',508,my,t,1.26);lane(im,'outM',360,fy,t*1.45)
 if key=='終幕':lane(im,'outT',235,depth_at(466,321,ease(u)),t+.28)
 return im
def demonstrate(u):
 im=station();doll(im,'M',340,423,215);clerk(im,'plain',605,188,204)
 # A moving physical phone preserves registration with the same faces behind the glass.
 augmented=im.copy();clerk(augmented,'filter',605,188,204)
 q=ease((u-.10)/.33);dx=round(340+265*q);dy=round(214+371*ease((u-.57)/.31))
 w,h=222,153;x=dx-w//2;y=dy-h//2
 glass=augmented.crop((x,y,x+w,y+h))
 if y<H:
  box(im,(x-8,y-9,x+w+8,y+h+10),'#2c3338','#141c1e',13)
  im.paste(glass,(x,y))
  if q>.80 and y<157:focus(im,605,188,51,58)
 return im

# A clean skin plate and single antialiased lip path prevent remnants of the original open mouth.
base_hero=ns['hero']
left,top,right,bottom=449,191,502,246
scale=6;pw=(right-left)*scale;ph=(bottom-top)*scale
clean=base_hero.crop((left,top,right,bottom)).resize((pw,ph),Image.Resampling.BICUBIC)
src=clean.copy();skin=Image.new('RGB',clean.size)
for yy in range(ph):
 yl=top+yy/scale;L=base_hero.getpixel((450,round(yl)));Rr=base_hero.getpixel((500,round(yl)))
 for xx in range(pw):
  pos=max(0,min(1,(left+xx/scale-450)/50));skin.putpixel((xx,yy),tuple(round(v+(w-v)*pos) for v,w in zip(L,Rr)))
def loc(x,y):return ((x-left)*scale,(y-top)*scale)
mask=Image.new('L',clean.size);ImageDraw.Draw(mask).polygon([loc(*a) for a in [(451,213),(466,211),(477,202),(491,198),(495,193),(499,194),(500,218),(494,238),(486,245),(471,244),(458,231),(450,219)]],fill=255)
clean.paste(skin,(0,0),mask.filter(ImageFilter.GaussianBlur(1.4*scale)))
def bez(a,b,c,d,t):
 return tuple((1-t)**3*v+3*(1-t)**2*t*w+3*(1-t)*t*t*x+t**3*y for v,w,x,y in zip(a,b,c,d))
def mouth_frame(opening):
 a=(455.1,216.9);z=(494.4,198.6);img=clean.copy();draw=ImageDraw.Draw(img)
 upper=[bez(a,(467,219),(481.7,203.4),z,i/72) for i in range(73)]
 lower=[bez(a,(465,244),(499.4,258.2),z,i/72) for i in range(73)]
 bot=[(x+opening*(bx-x),y+opening*(by-y)) for (x,y),(bx,by) in zip(upper,lower)]
 if opening<.055:draw.line([loc(*v) for v in upper],fill='#81493e',width=round(scale*.94))
 else:
  shape=[loc(*v) for v in upper]+[loc(*v) for v in reversed(bot)]
  draw.polygon(shape,fill='#a55155')
  band=[loc(x+(bx-x)*.43,y+(by-y)*(.54-.17*math.sin(i/72*math.pi))) for i,((x,y),(bx,by)) in enumerate(zip(upper,bot))]
  draw.polygon(band+[loc(*v) for v in reversed(bot)],fill='#ed8b87')
  draw.line([loc(*v) for v in upper],fill='#673c37',width=scale)
  draw.line([loc(*v) for v in bot],fill='#a6635a',width=max(2,round(scale*.65)))
 out=base_hero.copy();out.paste(img.resize((right-left,bottom-top),Image.Resampling.LANCZOS),(left,top));return out
singposes=[mouth_frame(a) for a in (0,.15,.28,.44,.59,.76,.93)]
song_start=next(st for key,n,st,ev in plan if key=='歌');song_n=next(n for key,n,st,ev in plan if key=='歌')
def viseme(j):
 # Use a short attack/release envelope, with a syllable pulse so adjacent sustained notes articulate.
 rms=[]
 for off in (-1,0,1):
  pos=(song_start+max(0,min(song_n-1,j+off)))*2000;rms.append(audioop.rms(audio[pos:pos+2000],2))
 val=sum(x*k for x,k in zip(rms,(.23,.54,.23)))
 return min(6,max(0,round((val-230)/520*(.85+.15*math.cos((j-7)*math.pi*2/7.2)))))

current_number=6
def station(num=None):
 num=current_number if num is None else num
 return ns['back']('stairs' if num==8 else 'normal',num).copy()
def ordinary_pass(u,t):
 im=station(6 if u<.88 else 7);q=ease(u/.87)
 figures=[('plainwalk',724,depth_at(365,531,q),t,1.25),('outM',367,depth_at(443,298,q),t,1),('outT',226,depth_at(433,295,q),t+.3,1)]
 for k,nx,y,clock,factor in sorted(figures,key=lambda v:v[2]):lane(im,k,nx,y,clock,factor)
 return im
