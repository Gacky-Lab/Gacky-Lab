cl=lambda v:max(0,min(1,v))
def ease(v):return .5-.5*math.cos(math.pi*cl(v))
def txt(im,x,y,s,size,fg='#303539',anchor='mm'):ns['txt'](ImageDraw.Draw(im),(x,y),s,size,fg,anchor)
def box(im,coords,fill,edge='#354345',rad=8):
 ImageDraw.Draw(im).rounded_rectangle(tuple(map(int,coords)),rad,fill=fill,outline=edge,width=2)
def doll(im,k,x,y,h,p=0,flip=False):
 a=ns['sprite'](k,max(2,round(h)),p)
 if flip:a=ImageOps.mirror(a)
 im.paste(a,(round(x-a.width/2),round(y-a.height)),a)
@lru_cache(1024)
def unused(): pass
