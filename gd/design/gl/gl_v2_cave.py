"""Flamewall-style glow deco (its vocabulary + palette, my own structures). Layers: black void with brick columns + gold bg pieces;
a lit orange corridor around the route with spiky black edges + rock chunks; gold-block floor; hanging lanterns; suns; route details."""
import sys,json,math,cv2; sys.path.insert(0,'../../tools'); import gdrender as g; from masses import mass
from shapely.geometry import Polygon,Point
RT=json.load(open('route.json')); W,H=720,420; PATH=[(x,y) for x,y,_ in RT['path']]
BLK=(0,0,0); ORGD=(150,55,25); ORG=(205,95,40); ORGL=(245,150,70); GOLD=(255,200,60); PALE=(255,238,165); BRICK=(105,32,22); RUST=(95,42,20)
O=[]; ob=lambda **k: O.append(k)
floor=[(0,0),(0,60),(180,60),(180,30),(270,30),(270,90),(390,90),(390,30),(540,30),(540,150),(630,150),(630,90),(720,90),(720,0)]
# corridor ceiling: per 30-unit column, the path's top + clearance, limited to 45-degree changes
cols=list(range(0,W+1,30)); top=[]
for x in cols:
    ys=[y for px,y in PATH if abs(px-x)<=45]; top.append(math.ceil((max(ys or [150])+120)/30)*30)
for _ in range(3):
    for i in range(1,len(top)): top[i]=max(top[i],top[i-1]-30)
    for i in range(len(top)-2,-1,-1): top[i]=max(top[i],top[i+1]-30)
ceil_line=list(zip(cols,top)); corr=Polygon(floor[1:-1]+ceil_line[::-1]); FL=Polygon(floor)
inside=lambda x,y: corr.contains(Point(x,y))
# ---- L1 void: brick columns (faint), gold framed squares, bars, dots on a column grid
for cx in range(30,W,90):                                                  # brick columns: 2 bricks wide, framed edges
    for cy in range(15,H,30):
        for dx in (-15,15): ob(s='lightsquare_05_brick02',x=cx+dx+(8 if (cy//30)%2 else -8),y=cy,sx=.9,base=BRICK,op=.7,z=1)
    ob(s='lightsquare_01_05_color',x=cx-31,y=210,sx=.08,sy=14,base=(150,50,30),op=.8,z=1.05); ob(s='lightsquare_01_05_color',x=cx+31,y=210,sx=.08,sy=14,base=(150,50,30),op=.8,z=1.05)
for i,cx in enumerate(range(30,W,90)):
    for j,cy in enumerate(range(30,H,60)):
        k=(i*2+j)%4
        if inside(cx,cy) or FL.contains(Point(cx,cy)) and cy>FL.bounds[1]+20 and False: continue
        if FL.contains(Point(cx,cy)): continue
        if k==0: ob(s='lightsquare_01_05_color',x=cx,y=cy,sc=.55,base=ORG,z=1.2); ob(s='lightsquare_02_01',x=cx,y=cy,sc=.9,base=GOLD,glow=ORGL,z=1.3)   # framed glow square
        elif k==1: ob(s='lightsquare_01_05_color',x=cx,y=cy,sx=.28,sy=1.1,base=GOLD,z=1.2); ob(s='lightsquare_02_01',x=cx,y=cy,sx=.4,sy=1.25,base=PALE,glow=ORGL,z=1.3)  # glow bar
        elif k==2: ob(s='lightsquare_01_05_color',x=cx,y=cy,sc=.35,base=ORG,z=1.2); ob(s='lightsquare_02_01',x=cx,y=cy,sc=.5,base=GOLD,glow=ORGL,z=1.3)   # small framed square
        if (i+j)%2: ob(s='d_ball_01',x=cx+45,y=cy+30,sc=.2,base=PALE,z=1.3); ob(s='d_ball_01',x=cx+45,y=cy+30,sc=.4,base=ORGL,op=.4,z=1.25)   # dot between columns
# ---- L2 corridor: lit orange fill with faint bricks through it, warm falloff, diagonal beams, rusty machinery
for o in mass(list(corr.exterior.coords)[:-1],fill=ORG,line=None,z=2): o['op']=.8; O.append(o)
for k in range(-6,24):
    x0=k*60; ob(s='lightsquare_01_05_color',x=x0,y=210,rot=-45,sx=.5,sy=16,base=ORGD,op=.35,z=2.2)          # darker diagonal stripes
for (x,y,s_) in ((120,190,'d_cogwheel_02'),(360,250,'d_cogwheel_03'),(600,300,'d_cogwheel_02'),(255,140,'d_wheel_02')):
    if inside(x,y): ob(s=s_,x=x,y=y,sc=.9,base=RUST,op=.8,z=2.3)
# ---- L3 corridor edges: black d_spikes pointing into the light + rock chunks at every 3rd step
ring=list(corr.exterior.coords)
for (x0,y0),(x1,y1) in zip(ring,ring[1:]):
    L=math.hypot(x1-x0,y1-y0)
    if L<1: continue
    ux,uy=(x1-x0)/L,(y1-y0)/L; nx,ny=-uy,ux
    if not inside(x0+ux*L/2+nx*5,y0+uy*L/2+ny*5): nx,ny=-nx,-ny
    on_floor=FL.buffer(1).contains(Point(x0+ux*L/2,y0+uy*L/2)) and abs(ny)>.9 and ny>0
    if on_floor: continue                                                     # standable tops get gold blocks instead
    n=max(1,int(L//24))
    for i in range(n):
        t=(i+.5)*L/n; px,py=x0+ux*t,y0+uy*t; rot=math.degrees(math.atan2(nx,ny))
        ob(s=('d_spikes_01','d_spikes_04')[i%2],x=round(px+nx*6),y=round(py+ny*6),rot=round(rot),sc=(.45,.7)[i%2],base=BLK,z=3)
        if i%3==1: ob(s=('d_thorn_01','d_thorn_03','d_thorn_05')[(i//3)%3],x=round(px+nx*16),y=round(py+ny*16),rot=(i*37)%360,sc=.55,base=BLK,z=3.1)
# ---- L4 suns (one hangs in the upper corridor, one sinks behind the right floor block)
def sun(x,y,s):
    ob(s='blade_01',x=x,y=y,sc=s*1.3,quad=1,base=GOLD,op=.45,z=3.4)                       # soft gold petal halo (Flamewall's flower glow)
    ob(s='d_circle_02',x=x,y=y,sc=s*.9,base=PALE,z=3.5); ob(s='blade_01',x=x,y=y,sc=s*1.05,quad=1,base=PALE,z=3.51)
    ob(s='d_cartwheel_01',x=x,y=y,sc=s*.85,quad=1,base=(50,30,10),z=3.52); ob(s='d_ball_01',x=x,y=y,sc=s*.18,base=GOLD,z=3.53)
sun(150,300,1.0); sun(675,180,.8)
# ---- L5 floor: standable surface = chain of gold blocks (frame + triangle-with-square detail in a 4-step cycle); body stays black
for o in mass(floor,fill=BLK,line=None,z=4.8): O.append(o)
segs=[((0,60),(180,60)),((270,90),(390,90)),((540,150),(630,150)),((630,90),(720,90)),((180,30),(270,30)),((390,30),(540,30))]
for (a,y),(b,_) in segs:
    pit=y==30
    for i,x in enumerate(range(a+15,b,30)):
        cy=y-15
        ob(s='lightsquare_01_05_color',x=x,y=cy,base=BLK,z=5); ob(s='lightsquare_02_01',x=x,y=cy,base=GOLD,glow=ORGL,z=5.1)
        if pit: continue
        k=(i+a//30)%4
        if k in (0,2): ob(s='lighttriangle_05_02_color',x=x,y=cy,rot=(0,0,90,0)[k],fx=k==2,base=GOLD,z=5.05)
        elif k==1: ob(s='lightsquare_02_01',x=x,y=cy,sc=.42,base=GOLD,z=5.1)
    if not pit:                                                                # second row: framed windows every other block
        for i,x in enumerate(range(a+15,b,60)): ob(s='lightsquare_02_01',x=x,y=y-45,sc=.5,base=GOLD,op=.8,z=5.1)
# ---- L6 hanging lanterns from the ceiling (chain -> brick lantern -> point), where the path is far below
for x in (75,405,555):
    t=[tt for c,tt in ceil_line if c>=x][0]; ylo=max(y for px,y in PATH if abs(px-x)<40)
    yl=int(math.ceil(max(ylo+75,t-90)))
    for yy in range(t-12,yl+30,-24): ob(s='d_03_chain_01',x=x,y=yy,base=GOLD,z=4.4)
    ob(s='lightsquare_05_brick03',x=x,y=yl,base=ORG,z=4.5); ob(s='lightsquare_02_01',x=x,y=yl,base=GOLD,glow=ORGL,z=4.6)
    ob(s='d_ball_08',x=x,y=yl-30,rot=180,sc=.75,base=GOLD,z=4.55); ob(s='d_ball_08',x=x,y=yl-28,rot=180,sc=.55,base=BLK,z=4.56)
# ---- L7 route details: small saws on the ceiling edge, diamonds along the jump arcs, cyan pixel trail
for x in (225,480):
    t=[tt for c,tt in ceil_line if c>=x][0]; ob(s='d_cogwheel_04',x=x,y=t-8,sc=.8,base=PALE,glow=GOLD,z=3.6)
for k in range(0,len(PATH),9):
    x,y=PATH[k]; air=not FL.buffer(4).contains(Point(x,y-16))
    if air and k%18==0: ob(s='d_ball_04',x=round(x),y=round(y)+40,sc=.5,base=GOLD,z=4.7); ob(s='d_ball_04',x=round(x),y=round(y)+40,sc=.36,base=BLK,z=4.71)
    if k%27==0: ob(s='lightsquare_01_05_color',x=round(x)-6,y=round(y)-4,sc=.1,base=(140,240,255),op=.9,add=1,z=6)
for (a,b,c_,d) in RT['hazards']: ob(s='spike_01',x=(a+c_)/2,y=45,base=BLK,glow=GOLD,z=7)
OX,OY=RT['orb']; ob(s='ring_01',x=OX,y=OY,base=(255,230,0),glow=(255,200,0),z=7)
cv2.imwrite('fw.png',g.render(O,W,H,((0,0,0),(0,0,0)))); print('objects',len(O),'types',len({o['s'] for o in O}))
