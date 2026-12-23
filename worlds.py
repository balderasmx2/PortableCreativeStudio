"""Original paper-cut landscape and a single animated, alpha-bearing traveler."""
import math,random
from stageplan import mode,camera_position,follows
from PIL import Image,ImageDraw,ImageFilter,ImageColor,ImageChops
from functools import lru_cache
from math import sin,cos,pi
W,H=960,540
LOOKS={'ember':'Ember Ridge','tide':'Moon Tide'}
def mix(a,b,t):
    return tuple(round(x*(1-t)+y*t) for x,y in zip(a if isinstance(a,tuple) else ImageColor.getrgb(a),ImageColor.getrgb(b)))

def pine(d,x,y,h,c,r):
    d.line((x,y,x,y-h),c,max(1,int(h*.016)))
    for j in range(18):
        z=(j+1)/20
        for sign in (-1,1):
            u=x+sign*h*z*r.uniform(.11,.27)
            v=y-h+h*z*.85
            d.polygon([(x,v-h*.16),(u,v+h*.07),((x+u)/2,v+h*.026),(u+sign*h*.034,v+h*.098),(x,v+h*.06)],c)

@lru_cache(maxsize=2)
def world(name):
    night=name=='tide'
    r=random.Random(745+night)
    w=1200
    sky=Image.new('RGB',(w,H));d=ImageDraw.Draw(sky)
    a,b,c=('#081330','#176477','#94ffed') if night else ('#9e343e','#ff8854','#ffdfa0')
    for y in range(H):d.line((0,y,w,y),mix(a,b,y/150) if y<150 else mix(b,c,min(1,(y-150)/180)))
    x,y=(376,162) if night else (817,168)
    if night:
        for j in range(470):
            xx,yy=r.randrange(w),r.randrange(240)
            d.point((xx,yy),'#c3dbf6')
            if j%32==0:d.ellipse((xx,yy,xx+1,yy+1),'#c4ecfc')
    for i in range(7):
        s=94+i*4
        d.arc((x-s,y-s,x+s,y+s),185+i*9,273+i*11,fill=('#438b9d' if night else '#ffae72'))
    d.ellipse((x-89,y-89,x+89,y+89),'#e4ffed' if night else '#fff2b6')
    if night:d.ellipse((x-50,y-105,x+108,y+53),'#15435d')
    for j in range(68):
        xx,yy=r.randrange(w),r.randrange(55,276)
        d.line((xx,yy,xx+r.randrange(15,160),yy),mix(sky.getpixel((xx,yy)),c,.38),r.choice([1,1,2,3]))
    layers=[sky]
    palette=['#468793','#246370','#184154','#0b273d','#071627'] if night else ['#db7155','#ae4944','#713044','#3d2338','#17172a']
    for j,color in enumerate(palette):
        layer=Image.new('RGBA',(w,H));d=ImageDraw.Draw(layer)
        heights=[]
        for i in range(w):
            u=i-600
            h=302+44*j-abs(u)*(.22+.035*j)+sin(i*.015+j*5)*41+sin(i*.048+j)*11+sin(i*.13)*3+r.uniform(-4,4)
            if night:h+=22
            heights.append(h)
        d.polygon([(0,H)]+list(enumerate(heights))+[(w,H)],color)
        for i in range(0,w,r.randint(2,4)):
            if j>1:pine(d,i,heights[i]+5,r.uniform(4,11)*2**(j-2),color,r)
            elif i%5==0:d.line((i,heights[i],i-28,heights[i]+55),mix(color,c,.14))
        if j<4:
            fog=Image.new('RGBA',layer.size);fd=ImageDraw.Draw(fog)
            for m in range(46):
                xx=r.randrange(w);yy=r.randrange(278+j*40,340+j*40)
                fd.ellipse((xx-125,yy-7,xx+125,yy+7),ImageColor.getrgb(c)+(63,))
            layer=Image.alpha_composite(layer,fog.filter(ImageFilter.GaussianBlur(8)))
        layers.append(layer)
    return layers

@lru_cache(maxsize=1)
def gray():
    a=Image.new('RGB',(W,H));d=ImageDraw.Draw(a)
    for y in range(H):d.line((0,y,W,y),mix('#606972','#c8c9c3',min(1,y/405)))
    for x in range(60,W,140):
        for y in (85,230,367):
            for k in [-1,1]:d.line((x-5,y-5*k,x+5,y+5*k),'#555f67',2)
    d.rectangle((0,405,W,H),'#80878a')
    for i in range(10):d.line((480+(i-5)*90,405,480+(i-5)*210,H),'#999fa2')
    for y in (416,436,474,531):d.line((0,y,W,y),'#999fa2')
    return a

def backdrop(name,t,travel,offset=None):
    layers=world(name);out=None
    for j,layer in enumerate(layers):
        x=120+round(((t-.5)*travel if offset is None else offset)*(94-17*j))
        tile=layer.crop((x,0,x+W,H))
        if j==0:out=tile
        else:out.paste(tile,(0,0),tile)
        if j==1:
            d=ImageDraw.Draw(out)
            for n in range(9):
                u=115+n*20+125*t;v=103+16*sin(n*4)+20*cos(2*t+n)
                z=5*sin(22*t+3*n)
                d.line([(u-7,v-z),(u-3,v-1),(u,v+2),(u+4,v-2),(u+8,v-z)],'#1c2939',2)
    return out

def traveler(t,scale):
    # Local puppet coordinates in pixels, origin at the feet.
    art=Image.new('RGBA',(660,720));d=ImageDraw.Draw(art)
    def xy(p):return (420+2*p[0],680+2*p[1])
    def poly(c,*pts):d.polygon([xy(p) for p in pts],c)
    def line(c,w,*pts):d.line([xy(p) for p in pts],c,round(w*2),joint='curve')
    black='#171829';blue='#303048';red='#c33224';fire='#ff6330';gold='#ffbd64'
    angle=2*pi*t*3
    rise=2*sin(angle*2)
    for s in [-1,1]:
        x=19*s
        poly(black,(s*15,-104),(s*8,-49),(x-8,-9),(x+9,-8),(s*31,-68),(s*25,-100))
        poly(black,(x-8,-12),(x+8,-12),(x+19,-5),(x+19,0),(x-10,0))
        for j in range(3):line(blue,2,(x-6,-17-5*j),(x+7,-20-5*j))
    # Staff, gloved arm and bronze finial
    a=5*sin(angle)
    line('#36202b',5,(69,0),(58+a,-245))
    line('#ed9961',1,(71,0),(60+a,-245))
    for k in (9,6):d.ellipse([xy((58+a-k,-244-k)),xy((58+a+k,-244+k))],outline=gold if k==6 else black,width=5)
    line(black,18,(18,-190),(38,-139),(62+a*.6,-164))
    line('#764036',4,(25,-187),(43,-148),(59+a*.6,-167))
    for i in range(4):line('#222031',3,(58+a*.6,-169+i*3),(68+a*.6,-168+i*3))
    poly(blue,(-34,-174),(-46,-60),(-12,-51),(6,-63),(46,-55),(30,-188))
    poly(black,(-27,-139),(-32,-52),(2,-61),(15,-57),(7,-163))
    poly(black,(-15,-258),(21,-257),(24,-233),(16,-214),(-12,-213),(-25,-240))
    # Two wind-driven scarf tails
    for k in (1,0):
        pts=[]
        for j in range(86):
            p=j/85;pts.append((-8-p*(184-k*36),-212+rise+p*(12+34*k)+p*12*sin(p*9-19*t+k)+8*sin(p*5-11*t)))
        poly('#982336' if k else fire,*pts,*[(x,y+13*(1-j/94)) for j,(x,y) in reversed(list(enumerate(pts)))])
    h=12*sin(angle)
    poly(red,(-11,-218),(-35,-197),(-43,-153),(-87+h,-96),(-113+h,-79),(-71+h,-84),(-76+h,-72),(-21,-83),(1,-74),(24,-101),(35,-184),(18,-214))
    poly('#811e32',(-18,-201),(-40,-136),(-94+h,-83),(-57,-91),(-67,-75),(-23,-85),(8,-143))
    poly('#531c30',(12,-205),(-6,-133),(-37,-82),(1,-74),(24,-101),(33,-169))
    poly(fire,(-17,-211),(-33,-197),(-48,-139),(-25,-171),(-2,-198))
    line(gold,2,(20,-212),(35,-188),(26,-121))
    line('#f87539',2,(-72+h,-76),(-23,-87),(0,-79),(15,-100))
    for j in range(3):line('#f78342',4,(-21,-221+j*4),(11,-213+j*4),(25,-220+j*4))
    # Woven conical hat
    y=-249+rise
    poly(black,(-69,y+11),(1,y-31),(68,y+17),(17,y+24),(-31,y+21))
    poly('#cf6731',(-69,y+11),(-5,y-31),(5,y-30),(68,y+15),(15,y+8))
    poly('#78302a',(-69,y+11),(-5,y-31),(17,y+9))
    for x in range(-62,64,5):line('#ea9747' if x>0 else '#ad4a28',1,(0,y-28),(x,y+9+abs(x)*.045))
    line(gold,2,(-68,y+11),(1,y+8),(68,y+15),(4,y-29))
    return art.resize((round(330*scale),round(360*scale)),Image.Resampling.LANCZOS)

def frame(plan,f):
    t=f/143;c=plan['camera'];actor=plan['objects'][0]
    x,z,_=[a+(b-a)*t for a,b in zip(actor['a'],actor['b'])]
    cx,forward=camera_position(plan,c,t)
    depth=z-forward
    if depth<.5:raise ValueError('Actor is too close to camera')
    focal=W*c['lens']/36
    tracking=follows(plan,c)
    aim=depth if tracking else plan['meters'][1]-forward
    if aim<=.05:raise ValueError('Camera crosses the aim point.')
    anchor=W//2 if tracking else round(W/2+focal*((x-cx)/depth+cx/aim))
    foot=round(H/2+focal*(c['height']/depth-(c['height']-c['target'])/aim))
    scale=1.77*focal/depth/280
    if not .24<scale<1.85 or not 65*scale<anchor<W-72*scale or foot>H or foot<285*scale:
        raise ValueError('Traveler leaves the shot. Try a wider lens or adjust actor depth and camera height.')
    body=traveler(0 if mode(plan)=='lock' else t,scale)
    pos=anchor-round(210*scale),foot-round(340*scale)
    fg=Image.new('RGBA',(W,H));fg.paste(body,pos)
    mask=fg.getchannel('A')
    offset=None
    if 'arc' in c:
        offset=max(-1.2,min(1.2,cx-camera_position(plan,c,.5)[0]))
    layers=[gray().copy()]+[backdrop(n,t,c['travel'],offset) for n in LOOKS]
    for i,layer in enumerate(layers):
        d=ImageDraw.Draw(layer)
        if i:
            r=random.Random(19)
            outline=[(u,foot-1+int(max(abs(u-anchor)-70,0)*.32)+r.randint(-3,3)) for u in range(-5,W+6,7)]
            d.polygon([(-5,H)]+outline+[(W+5,H)],'#121523')
            for j in range(160):
                a=r.randint(-150,150);b=foot+max(abs(a)-70,0)*.32
                d.line((anchor+a,b+6,anchor+a-8,b-r.random()*16),'#131626',2)
        else:d.ellipse((anchor-92,foot-6,anchor+90,foot+6),'#515565')
        layer.paste(fg,(0,0),mask)
    return layers,mask
