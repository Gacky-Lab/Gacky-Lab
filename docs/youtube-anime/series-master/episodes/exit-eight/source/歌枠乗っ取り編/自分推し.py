def keyed(im):
 im=im.convert('RGB');r,g,b=im.split()
 alpha=ImageChops.subtract(ImageChops.darker(r,b),g).point(lambda v:255 if v<41 else max(0,255-(v-41)*5))
 im.putalpha(alpha);return im
sheet=Image.open(D/'汗.png');w,h=sheet.size
wipes=[keyed(sheet.crop((round(i*w/4),0,round((i+1)*w/4),h)).resize((390,520),Image.Resampling.LANCZOS)) for i in range(4)]
# Register the actual fingers and handkerchief as one moving limb, pivoting from his bent elbow.
arm=Image.new('L',(390,520));poly=[(2,242),(0,211),(37,153),(95,104),(102,55),(135,39),(173,31),(205,28),(217,83),(191,94),(150,108),(120,147),(84,197),(72,228),(72,259),(38,265),(18,254)]
ImageDraw.Draw(arm).polygon(poly,fill=255);arm=arm.filter(ImageFilter.GaussianBlur(.9))
limb=wipes[3].copy();limb.putalpha(ImageChops.multiply(limb.getchannel('A'),arm))
under=wipes[3].copy();under.paste(wipes[0],(0,0),arm)
@lru_cache(48)
def dab(tick):
 plate=under.copy();rot=limb.rotate(tick/2,Image.Resampling.BICUBIC,center=(37,225));plate.alpha_composite(rot);return plate
def wipe_scene(key,u,t,pm,pt):
 im=station();doll(im,'T',153,423,195,pt);doll(im,'point' if key=='遮蔽' else 'M',333,424,209,pm if key=='お願い' else 0)
 if key=='お願い':
  if u<.50:cel=wipes[0]
  elif u<.80:cel=wipes[1]
  elif u<.86:cel=wipes[2]
  else:cel=dab(round(14-14*ease((u-.86)/.14)))
 else:
  if u<.72:cel=dab(round(9+14*math.sin(t*4)))
  elif u<.79:cel=wipes[2]
  elif u<.88:cel=wipes[1]
  else:cel=wipes[0]
 # Frame the gesture from the waist up, keeping elbow, wrist and forehead on camera.
 cel=cel.resize((287,383),Image.Resampling.LANCZOS)
 im.paste(cel,(456,108),cel)
 if key=='遮蔽':im=ns['zoom'](im,1.10+.09*ease(u),.79,.38)
 return im
mic_art=keyed(Image.open(D/'歌うミク.png').resize((780,780),Image.Resampling.LANCZOS));crop=mic_art.getchannel('A').getbbox()
for k in range(4):
 art=mic_art.copy()
 # Replace only the tiny original lip; the fingers, grip and mic remain a single intact cel.
 q=ImageDraw.Draw(art);x,y=403,325
 q.ellipse((x-15,y-15,x+15,y+12),fill=art.getpixel((x+14,y-2)))
 if k:q.ellipse((x-7,y-3,x+8,y+2+2*k),fill='#a75d61',outline='#49343a',width=2)
 else:q.line((x-7,y,x+7,y+1),fill='#503435',width=3)
 ns['actors']['heldmic',k]=art.crop(crop)
def mic_scene(u,t,amp,pt):
 im=station();doll(im,'T',205,423,201,pt);doll(im,'heldmic',380,422,227,min(3,round(amp*3)));clerk(im,'plain',607,206,192)
 return ns['zoom'](im,1.02+.10*ease(u),.46,.57)
@lru_cache(1)
def paddle():
 size=176;art=Image.new('RGBA',(size,219));q=ImageDraw.Draw(art)
 q.rounded_rectangle((80,124,96,216),6,fill='#eacbb0',outline='#695760',width=3)
 q.ellipse((4,2,172,171),fill='#f799c4',outline='#59354b',width=5)
 q.ellipse((12,10,164,162),fill='#fcebc4',outline='#fff7f3',width=4)
 port=ns['actors']['filter',0];hh=port.height
 head=port.crop((int(port.width*.24),0,int(port.width*.76),int(hh*.183)))
 head.thumbnail((120,111),Image.Resampling.LANCZOS);art.alpha_composite(head,(88-head.width//2,16))
 q.rounded_rectangle((18,119,158,150),8,fill='#c34576',outline='white',width=2)
 txt(art,88,134,'最推し',21,'white')
 return art
def renegade(im,x,y,t,rise,reveal):
 # Both feet stay on his shoes while the detached torso rises out of the floor.
 layer=Image.new('RGBA',im.size);d=ImageDraw.Draw(layer)
 def pos(a,b):
  return (x+174*(a+b*(.79+.01*rise)),y+174*b*(.40-1.15*rise))
 def line(seq,sz,col):
  pts=[pos(*v) for v in seq];ww=max(2,round(sz*174));d.line(pts,fill=col,width=ww,joint='curve')
  for xx,yy in pts:d.ellipse((xx-ww/2,yy-ww/2,xx+ww/2,yy+ww/2),fill=col)
 ink=(43,39,55,195);s=math.sin(t*7);c=math.cos(t*7)
 line([(-.09,0),(-.12,.27),(.01,.49)],.105,ink);line([(.10,0),(.21,.27),(.01,.49)],.105,ink);line([(.01,.49),(.04,.84)],.16,ink)
 xx,yy=pos(.05,1.01);d.ellipse((xx-14,yy-12,xx+14,yy+12),fill=ink)
 for side in (-1,1):
  end=(side*(.32+.09*s),.94+side*.24*c)
  if side==1:end=(end[0]*(1-reveal)+(.29+.026*s)*reveal,end[1]*(1-reveal)+(.98+.015*c)*reveal)
  line([(.04,.76),(side*.25,.69),end],.075,ink)
  if side<0 or reveal<.25:line([end,(end[0]+side*.13,end[1]+.25)],.057,'#5dece8' if side==1 else '#f19ed5')
 hand=pos(*end);im.paste(layer,(0,0),layer)
 if reveal>.04:
  fan=paddle();sz=max(8,round(121*reveal));pic=fan.resize((sz,round(sz*219/176)),Image.Resampling.LANCZOS)
  im.paste(pic,(round(hand[0]-sz*.5),round(hand[1]-pic.height*.96)),pic)
