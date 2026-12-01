# Full-body poses, registered to their planted shoe. Torso and twin tails follow the change in weight.
atlas('ダンス前.png',['squat','knee','lunge'],[(0,233),(240,471),(476,720)])
atlas('ダンス後.png',['spin','star','finish'],[(0,234),(239,476),(481,720)])
recv=keyed(Image.open(D/'受け手.png'));recv=recv.crop(recv.getchannel('A').getbbox())
poses={'squat':248,'knee':321,'lunge':236,'spin':308,'star':291,'finish':236,'filter':303,'heart':303}
def warp_pose(k,h,phase,lean):
 im=ns['sprite'](k,round(h),0);w,hh=im.size;pad=28
 a=Image.new('RGBA',(w+2*pad,hh+8));a.alpha_composite(im,(pad,4));ww,ht=a.size
 mesh=[]
 for i in range(6):
  ya=round(i*ht/6);yb=round((i+1)*ht/6)
  def offset(y):
   f=1-y/ht
   return lean*(f**1.5)+math.sin(phase*math.tau-f*1.9)*6*f
  oa,ob=offset(ya),offset(yb)
  mesh.append(((0,ya,ww,yb),(-oa,ya,-ob,yb,ww-ob,yb,ww-oa,ya)))
 return a.transform(a.size,Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)
def dancer_at(im,k,x,feet,phase,lean,jump,squish,turn=1):
 h=poses[k]*(1-squish);pic=warp_pose(k,h,phase,lean)
 if turn!=1:pic=pic.resize((max(5,round(pic.width*abs(turn))),pic.height),Image.Resampling.BICUBIC)
 if turn<0:pic=ImageOps.mirror(pic)
 dd=ImageDraw.Draw(im,'RGBA');dd.ellipse((x-42+jump*.21,feet-4,x+42-jump*.21,feet+3),fill=(39,36,44,60))
 im.paste(pic,(round(x-pic.width/2),round(feet-jump-pic.height+4)),pic)
def dance_shot(j,n,amp):
 t=j/F;beat=max(0,(t-.2)*128/60);i=min(15,int(beat));f=beat-int(beat);hit=math.sin(math.pi*f)
 im=station(7)
 # Actual fluorescent passage remains visible as the camera lens follows the kick and leap.
 seq=['filter','squat','knee','lunge','lunge','knee','spin','spin','squat','knee','lunge','spin','squat','star','finish','finish']
 k=seq[i];xs=[440,435,465,498,491,452,432,428,405,429,478,460,445,446,445,445,445]
 x=xs[i]+(xs[i+1]-xs[i])*ease(f);lean=[0,-9,12,-15,14,11,0,0,-11,15,-12,0,7,0,-3,0][i]*hit
 lift=(48 if k=='star' else 23 if k=='knee' else 6 if k=='spin' else 1)*hit
 turn=1
 if k=='spin':turn=(1 if i%2 else -1)*(.48+.52*abs(math.cos(f*math.pi)))
 if beat>=15.60:k='heart'
 dancer_at(im,k,x,422 if k!='star' else 415,f,lean,lift,.075*(1-hit) if k not in ('finish','heart') else .015,turn)
 if 5.8<beat<7.8 or 12.7<beat<14:
  d=ImageDraw.Draw(im,'RGBA')
  for yy in (151,175,311,337):
   d.line((74,yy,132,yy+7),fill=(136,231,219,155),width=3);d.line((734,yy+7,792,yy),fill=(136,231,219,155),width=3)
 if i<2:im=ns['zoom'](im,1.65-.65*ease(beat/1.45),.52,.40)
 elif i>=14:im=ns['zoom'](im,1+.28*ease((beat-14)/1.2),.52,.63)
 film(im,viewers=min(80,12+round(68*ease(beat/16))));hearts(im,t,min(9,i//2))
 return im
def mixpoint(a,b,v):return (a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v)
def jointline(d,points,width,color):
 pts=[(round(a),round(b)) for a,b in points];d.line(pts,fill=color,width=width,joint='curve')
 for x,y in pts:d.ellipse((x-width//2,y-width//2,x+width//2,y+width//2),fill=color)
def shadow_fan(im,hand,collapse,release):
 lay=Image.new('RGBA',im.size);dd=ImageDraw.Draw(lay);ink=(42,36,52,212);c=collapse
 foot=(493,408);hip=mixpoint((604,323),(600,384),c);chest=mixpoint((650,259),(626,353),c);head=mixpoint((657,232),(642,340),c)
 jointline(dd,[foot,mixpoint((548,357),(566,398),c),hip],15,ink)
 jointline(dd,[(505,408),mixpoint((590,370),(628,404),c),hip],13,ink)
 jointline(dd,[hip,chest],25,ink);dd.ellipse((head[0]-17,head[1]-18,head[0]+17,head[1]+18),fill=ink)
 jointline(dd,[chest,mixpoint((641,294),(601,370),c),hand],10,ink)
 other=mixpoint((699,238),(644,370),c)
 jointline(dd,[chest,mixpoint((695,279),(669,358),c),other],10,ink)
 im.paste(lay,(0,0),lay)
 if release and not c:
  for y in [219,229]:ImageDraw.Draw(im).line((702,y,713,y-5), fill='#ffde86',width=2)
def fan_at(im,hand,ang,size,grip_layer=None):
 a=paddle().resize((size,round(size*219/176)),Image.Resampling.LANCZOS)
 # Rotate about the handle, keeping it under the owner's fingers.
 pad=round(size*1.6);can=Image.new('RGBA',(pad*2,pad*2))
 can.alpha_composite(a,(pad-size//2,pad-round(a.height*.94)))
 can=can.rotate(ang,Image.Resampling.BICUBIC,center=(pad,pad))
 im.paste(can,(round(hand[0]-pad),round(hand[1]-pad)),can)
 if grip_layer is not None:
  pic,pos=grip_layer;im.paste(pic,pos,pic)
def exchange(t):
 im=station(7);scale=306/recv.height;pic=recv.resize((round(recv.width*scale),306),Image.Resampling.LANCZOS)
 left,top=422,102
 im.paste(pic,(left,top),pic)
 grip=(left+pic.width*.946,top+pic.height*.300);start=(679,254);fold=ease((t-6.05)/.63)
 offered=ease((t-.38)/1.12)
 returned=ease((t-4.48)/1.05)
 caught=(t>=1.47 and t<4.48)
 contact=mixpoint(start,grip,offered)
 if t>=4.48:contact=mixpoint(grip,start,returned)
 contact=mixpoint(contact,(631,376),fold)
 shand=contact if not caught else mixpoint(grip,(666,296),ease((t-1.47)/.54)*(1-ease((t-3.97)/.50)))
 shadow_fan(im,shand,fold,caught)
 ang=-6
 if caught:ang=4+(37+21*math.sin((t-2.6)*math.tau/.44))*ease((t-2.2)/.28)*(1-ease((t-3.85)/.40))
 elif fold:ang=-6+22*fold
 finger=None
 if caught or math.dist(contact,grip)<6:
  box0=(int(pic.width*.887),int(pic.height*.265),pic.width,int(pic.height*.344));fg=pic.crop(box0)
  finger=(fg,(left+box0[0],top+box0[1]))
 fan_at(im,contact,ang,95,finger)
 doll(im,'T',160,425,192);doll(im,'point' if t>6.15 else 'M',310,426,207)
 if fold>.80:
  # A single small heart floats up in the silence after the shadow folds.
  txt(im,672,321-15*min(1,t-6.6),'♥',19,'#bf6789')
 return ns['zoom'](im,1.09+.07*ease(t/.65),.71,.59)
def aftermath(t,pm):
 im=exchange(7.6)
 if t>1.7:
  # Cut back to Miku for the native game-rule call, then back to the marked hallway.
  im=station(7);doll(im,'T',213,425,204);doll(im,'M',397,430,222,pm)
  clerk(im,'plain',611,177,187);shadow_fan(im,(632,377),1,False);fan_at(im,(632,377),16,95)
 return im
