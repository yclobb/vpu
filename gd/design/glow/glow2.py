import sys,json,math,random,cv2; sys.path.insert(0,'../../tools'); import gdrender as g; from masses import mass,thorns
from shapely.geometry import Polygon,Point
W,H=720,420; RT=json.load(open('route.json')); R=random.Random(4)
BLK=(0,0,0); M1,M2,M3,M4=(70,10,55),(200,40,160),(255,110,215),(255,215,245)     # magenta ramp: dim / main / bright / hot
floor=[(0,0),(0,60),(180,60),(180,30),(270,30),(270,90),(390,90),(390,30),(540,30),(540,150),(630,150),(630,90),(720,90),(720,0)]
ceil=[(0,420),(0,330),(90,330),(150,270),(240,270),(240,300),(390,300),(450,360),(600,360),(660,300),(720,300),(720,420)]
O=[]
def ob(**k): O.append(k)
# ---- background: brick pillars + diagonal beams + dim cogwheels + framed squares + bars (all dim)
for x in (60,210,450,660):
    for y in range(0,420,30): ob(s='block009_01',x=x,y=y+15,base=M1,op=.55,z=1)
    ob(s='blockOutline_02',x=x-30,y=210,rot=90,sx=14,base=M2,op=.35,z=1.01); ob(s='blockOutline_02',x=x+30,y=210,rot=90,sx=14,base=M2,op=.35,z=1.01)
for x0 in (120,520): ob(s='blockOutlineThick_01',x=x0,y=210,rot=-55,sx=17,base=M1,op=.7,z=1.02)
for x,y,s in ((330,230,1.3),(600,140,1.0),(40,190,.9)): ob(s=R.choice(['d_cogwheel_01','d_cogwheel_02','d_cogwheel_03']),x=x,y=y,sc=s,base=(45,8,35),z=1.05)
def framed(x,y,sc=.6,z=1.5,op=1):
    ob(s='lightsquare_01_05_color',x=x,y=y,sc=sc*.62,base=M2,op=op,z=z); ob(s='blockOutline_01',x=x,y=y,sc=sc,base=M3,glow=M3,op=op,z=z+.01)
def bar(x,y,h=1.0,z=1.5,op=1):
    ob(s='lightsquare_01_05_color',x=x,y=y,sx=.3,sy=h,base=M3,glow=None,op=op,z=z); ob(s='blockOutline_01',x=x,y=y,sx=.36,sy=h*1.06,base=M4,glow=M3,op=op,z=z+.01)
for x,y in ((30,240),(165,375),(300,150),(420,170),(495,250),(690,230),(360,375)): framed(x,y,.55,1.5,.55)
for x,y in ((105,200),(255,200),(285,200),(570,230),(600,230),(690,330)): bar(x,y,1.1,1.5,.55)
# ---- suns (blade_01 + cartwheel, filled disc, halo): two, set into structures
def sun(x,y,s,z=2):
    for k,o_ in ((2.6,.08),(1.8,.12),(1.3,.18)): ob(s='d_circle_02',x=x,y=y,sc=k*s,base=M2,op=o_,add=1,z=z)
    ob(s='d_circle_02',x=x,y=y,sc=.9*s,base=M4,z=z+.01); ob(s='blade_01',x=x,y=y,sc=s,quad=1,base=BLK,z=z+.02)
    ob(s='d_cartwheel_01',x=x,y=y,sc=.72*s,quad=1,base=(30,5,25),z=z+.03); ob(s='d_circle_02',x=x,y=y,sc=.16*s,base=M4,z=z+.04)
sun(100,190,1.05); sun(640,225,1.2)
# ---- black thorny masses + debris
for m,sd in ((floor,1),(ceil,2)):
    O.extend(mass(m,fill=BLK,line=BLK,glow=False,z=4))
    for t in thorns(m,seed=sd,step=55): t['sc']*=1.3; O.append(t)
    P=Polygon(m); ring=P.exterior
    for i in range(int(ring.length//40)):                  # black rocks with a thin glowing rim, sitting on the edges
        p=ring.interpolate(R.uniform(0,ring.length)); r=R.uniform(0,90); s=R.uniform(.3,.5); tri=R.random()<.5
        ob(s='lighttriangle_01_02_color' if tri else 'lightsquare_01_05_color',x=p.x,y=p.y,rot=r,sc=s,base=BLK,z=4.6)
        ob(s='blockOutline_14' if tri else 'blockOutline_01',x=p.x,y=p.y,rot=r,sc=s,base=M2,op=.8,z=4.61)
# ---- glow blocks: magenta fill + glowing outline + varied black detail; black triangles with glowing rims
def gblock(x,y,v=None,z=5):
    v=R.randrange(6) if v is None else v
    ob(s='lightsquare_01_05_color',x=x,y=y,base=M3,z=z); ob(s='blockOutline_01',x=x,y=y,base=M4,glow=M3,z=z+.2)
    if v==0: ob(s='lighttriangle_01_02_color',x=x,y=y,sc=.9,base=BLK,fx=R.random()<.5,z=z+.1)
    if v==1: ob(s='blockOutline_01',x=x,y=y,sc=.55,base=BLK,z=z+.1); ob(s='lightsquare_01_05_color',x=x,y=y,sc=.2,base=BLK,z=z+.1)
    if v==2: ob(s='lightsquare_01_05_color',x=x-7,y=y+7,sc=.45,base=BLK,z=z+.1); ob(s='blockOutline_02',x=x+4,y=y-6,sx=.6,base=BLK,z=z+.1)
    if v==3: ob(s='block002_02',x=x,y=y,sc=.95,base=BLK,z=z+.1)
    if v==4: ob(s='lighttriangle_01_02_color',x=x+7,y=y-7,sc=.45,base=BLK,z=z+.1); ob(s='blockOutline_02',x=x-5,y=y+3,rot=90,sx=.6,base=BLK,z=z+.1); ob(s='blockOutline_02',x=x,y=y+8,sx=.6,base=BLK,z=z+.1)
    if v==5: ob(s='blockOutline_10',x=x,y=y,base=BLK,z=z+.1); ob(s='blockOutline_02',x=x,y=y,rot=45,sx=.9,base=BLK,z=z+.1)
def gcluster(poly,z=5):
    O.extend(mass(poly,fill=M3,line=M4,glow=True,z=z))
    P=Polygon(poly); xs=[p[0] for p in poly]; ys=[p[1] for p in poly]
    for cx in range(int(min(xs)),int(max(xs)),30):
        for cy in range(int(min(ys)),int(max(ys)),30):
            if P.contains(Polygon([(cx,cy),(cx+30,cy),(cx+30,cy+30),(cx,cy+30)]).buffer(-1)): detail(cx+15,cy+15,z=z+.1)
def detail(x,y,z):
    v=R.randrange(7)
    if v==0: ob(s='lighttriangle_01_02_color',x=x,y=y,sc=.9,base=BLK,fx=R.random()<.5,z=z)
    if v==1: ob(s='blockOutline_01',x=x,y=y,sc=.55,base=BLK,z=z); ob(s='lightsquare_01_05_color',x=x,y=y,sc=.2,base=BLK,z=z)
    if v==2: ob(s='lightsquare_01_05_color',x=x-7,y=y+7,sc=.45,base=BLK,z=z); ob(s='blockOutline_02',x=x+4,y=y-6,sx=.6,base=BLK,z=z)
    if v==3: ob(s='block002_02',x=x,y=y,sc=.95,base=BLK,z=z)
    if v==4: ob(s='blockOutline_02',x=x-5,y=y+3,rot=90,sx=.6,base=BLK,z=z); ob(s='blockOutline_02',x=x,y=y+8,sx=.6,base=BLK,z=z)
    if v==5: ob(s='blockOutline_02',x=x,y=y,rot=45,sx=1.3,base=BLK,z=z)
def tri(x,y,fx=0,fy=0,z=5):
    ob(s='lighttriangle_01_02_color',x=x,y=y,base=BLK,fx=fx,fy=fy,z=z); ob(s='blockOutline_14',x=x,y=y,fx=fx,fy=fy,base=M4,glow=M3,z=z+.2)
def spikedeco(x,y,down=False,z=5): ob(s='spike_01',x=x,y=y,fy=down,base=M4,glow=M3,z=z)   # black-fill spike with bright rim (deco, not hazard)
# chip A (x 270-390, top 90) and chip B (540-630, top 150) become glow-block towers rooted in the floor
gcluster([(270,90),(390,90),(390,60),(360,30),(300,30),(270,60)])          # chip A: block with chamfered base
gcluster([(540,150),(630,150),(630,30),(540,30)])                           # chip B tower

spikedeco(570,165-.0+0,False); 
# hanging structures from the ceiling (rooted by chains to the ceiling)
for cx,top,n in ((315,300,2),(510,360,3)):
    x0=cx-15*n; x1=cx+15*n; gcluster([(x0-30,top),(x1+30,top),(x1,top-30),(x0,top-30)])
    for k in range(n): spikedeco(cx+30*k-15*(n-1),top-45,True)
for cx,y0,y1 in ((150,240,270),(690,240,300)):
    for y in range(int(y0),int(y1),25): ob(s='chain_01',x=cx,y=y+12,base=M2,z=4.9)
    framed(cx,y0-15,.8,5.3)
# diamonds marking the jump arcs + dots + pixel particles
for x,y in ((140,120),(220,140),(410,250),(520,240),(690,130)):
    ob(s='lightsquare_01_05_color',x=x,y=y,rot=45,sc=.38,base=BLK,z=6); ob(s='blockOutline_01',x=x,y=y,rot=45,sc=.4,base=M4,glow=M3,z=6.01)
air=Polygon(floor).union(Polygon(ceil)); n=0
while n<30:
    x,y=R.uniform(5,715),R.uniform(5,415)
    if air.buffer(8).contains(Point(x,y)): continue
    if n<16: s=R.choice([.06,.09]); ob(s='d_circle_02',x=x,y=y,sc=s,base=M4,op=.9,add=1,z=1.6); ob(s='d_circle_02',x=x,y=y,sc=s*3,base=M2,op=.15,add=1,z=1.59)
    else: ob(s='lightsquare_01_05_color',x=x,y=y,sc=R.choice([.08,.12]),base=R.choice([M4,(120,255,255)]),op=.9,z=6)
    n+=1
# ---- gameplay
for (a,b,c_,d) in RT['hazards']: ob(s='spike_01',x=(a+c_)/2,y=45,base=(255,255,255),glow=(255,255,255),z=7)
OX,OY=RT['orb']; ob(s='ring_01',x=OX,y=OY,base=(255,230,0),glow=(255,200,0),z=7)
img=g.render(O,W,H,((150,35,115),(70,12,60))); cv2.imwrite('glow2.png',img)
ids=len({o['s'] for o in O}); print('objects',len(O),'distinct object types',ids)
