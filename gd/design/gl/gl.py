"""Flamewall-style glow deco (its vocabulary + palette, my own structures). Layers: black void with brick columns + gold bg pieces;
a lit orange corridor around the route with spiky black edges + rock chunks; gold-block floor; hanging lanterns; suns; route details."""
import sys,json,math,cv2; sys.path.insert(0,'../../tools'); import gdrender as g; from masses import mass
from shapely.geometry import Polygon,Point
RT=json.load(open('route.json')); W,H=720,420; PATH=[(x,y) for x,y,_ in RT['path']]
BLK=(0,0,0); ORGD=(150,55,25); ORG=(205,95,40); ORGL=(245,150,70); GOLD=(255,200,60); PALE=(255,238,165); BRICK=(105,32,22); RUST=(95,42,20)
O=[]; ob=lambda **k: O.append(k)
floor=[(0,0),(0,60),(180,60),(180,30),(270,30),(270,90),(390,90),(390,30),(540,30),(540,150),(630,150),(630,90),(720,90),(720,0)]
# composition: lit diagonal bands (45 deg) cutting through the black, like Flamewall's interleaving; my own band layout
from shapely.geometry import box
from shapely.ops import unary_union
SCR=box(0,0,W,H)
def band(c1,c2,sign=1):        # region between y = sign*x + c1 and y = sign*x + c2
    B=4000; return Polygon([(-B,sign*-B+c1),(B,sign*B+c1),(B,sign*B+c2),(-B,sign*-B+c2)])
corr=unary_union([band(-30,150),band(-390,-270),band(810,930,-1)]).intersection(SCR)
corr=corr.buffer(0)
FL=Polygon(floor)
inside=lambda x,y: corr.contains(Point(x,y))
# ---- L1 void: brick columns (faint), gold framed squares, bars, dots on a column grid
for cx in range(30,W,90):                                                  # brick columns: 2 bricks wide, framed edges
    for cy in range(15,H,30):
        for dx in (-15,15): ob(s='lightsquare_05_brick02',x=cx+dx+(8 if (cy//30)%2 else -8),y=cy,sx=.9,base=BRICK,op=.38,z=1)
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
for part in getattr(corr,'geoms',[corr]):                                   # lit fill with real 45-degree edges (mass() puts triangles on slopes)
    for o in mass([(round(x),round(y)) for x,y in list(part.exterior.coords)[:-1]],fill=ORG,line=None,z=2): o['op']=.9; O.append(o)
from shapely.geometry import LineString
for k in range(-12,24):
    seg_=LineString([(k*60-400,-400),(k*60+800,800)]).intersection(corr)
    for gseg in getattr(seg_,'geoms',[seg_]):
        if gseg.is_empty or gseg.length<10: continue
        (x0,y0),(x1,y1)=gseg.coords[0],gseg.coords[-1]
        ob(s='lightsquare_01_05_color',x=(x0+x1)/2,y=(y0+y1)/2,rot=-45,sx=.5,sy=gseg.length/30,base=ORGD,op=.35,z=2.2)
for (x,y,s_) in ((120,190,'d_cogwheel_02'),(360,250,'d_cogwheel_03'),(600,300,'d_cogwheel_02'),(255,140,'d_wheel_02')):
    if inside(x,y): ob(s=s_,x=x,y=y,sc=.9,base=RUST,op=.8,z=2.3)
# ---- L3 corridor edges: black d_spikes pointing into the light + rock chunks at every 3rd step
RINGS=[list(p.exterior.coords) for p in getattr(corr,'geoms',[corr])]
for (x0,y0),(x1,y1) in [e for r in RINGS for e in zip(r,r[1:])]:
    if (x0==x1 and x0 in (0,W)) or (y0==y1 and y0 in (0,H)): continue
    L=math.hypot(x1-x0,y1-y0)
    if L<1: continue
    ux,uy=(x1-x0)/L,(y1-y0)/L; nx,ny=-uy,ux
    if not inside(x0+ux*L/2+nx*5,y0+uy*L/2+ny*5): nx,ny=-nx,-ny
    n=max(1,int(L//24))
    for i in range(n):
        t=(i+.5)*L/n; px,py=x0+ux*t,y0+uy*t; rot=math.degrees(math.atan2(nx,ny))
        if FL.contains(Point(px,py)): continue
        ob(s=('d_spikes_01','d_spikes_04')[i%2],x=round(px+nx*6),y=round(py+ny*6),rot=round(rot),sc=(.45,.7)[i%2],base=BLK,z=3)
        if i%3==1: ob(s=('d_thorn_01','d_thorn_03','d_thorn_05')[(i//3)%3],x=round(px+nx*16),y=round(py+ny*16),rot=(i*37)%360,sc=.55,base=BLK,z=3.1)
# ---- L4 suns: the two lit points farthest from the route (open space), not on the floor
def pathdist(x,y): return min(math.hypot(x-px,y-py) for px,py in PATH[::3])
def sun(x,y,s):
    ob(s='blade_01',x=x,y=y,sc=s*1.3,quad=1,base=GOLD,op=.45,z=3.4)
    ob(s='d_circle_02',x=x,y=y,sc=s*.9,base=PALE,z=3.5); ob(s='blade_01',x=x,y=y,sc=s*1.05,quad=1,base=PALE,z=3.51)
    ob(s='d_cartwheel_01',x=x,y=y,sc=s*.85,quad=1,base=(50,30,10),z=3.52); ob(s='d_ball_01',x=x,y=y,sc=s*.18,base=GOLD,z=3.53)
cand=sorted([(pathdist(x,y),x,y) for x in range(45,W,30) for y in range(45,H,30) if 100<=y<=H-90 and corr.contains(Point(x,y)) and not FL.buffer(40).contains(Point(x,y))],reverse=True)
SUNS=[]
for d_,x,y in cand:
    if d_>85 and all(math.hypot(x-a_,y-b_)>250 for a_,b_ in SUNS): SUNS.append((x,y))
    if len(SUNS)==2: break
for x,y in SUNS: sun(x,y,.9)
# ---- L4b compact gold clusters ROOTED on the black where a band meets it: V-hangers from above, towers rising from below (varied types)
def cell(cx,cy,k):
    if k=='T':                                                          # black triangle pointing down, gold rim
        ob(s='d_ball_08',x=cx,y=cy,rot=180,sc=1.0,base=GOLD,z=4.6); ob(s='d_ball_08',x=cx,y=cy+2,rot=180,sc=.78,base=BLK,z=4.61); return
    if k=='U':
        ob(s='d_ball_08',x=cx,y=cy,sc=1.0,base=GOLD,z=4.6); ob(s='d_ball_08',x=cx,y=cy-2,sc=.78,base=BLK,z=4.61); return
    ob(s='d_circle_02',x=cx,y=cy,sc=1.3,base=GOLD,op=.22,add=1,z=4.5)                     # bloom
    ob(s='lightsquare_01_05_color',x=cx,y=cy,base=BLK,z=4.6); ob(s='lightsquare_02_01',x=cx,y=cy,base=GOLD,glow=ORGL,z=4.62)
    if k in 'LR': ob(s='lighttriangle_05_02_color',x=cx,y=cy,fx=k=='R',base=GOLD,z=4.61)
    if k=='F': ob(s='lightsquare_02_01',x=cx,y=cy,sc=.42,base=GOLD,z=4.63)
HANG={'V':[(-1,0,'L'),(0,0,'F'),(1,0,'R'),(-1,-1,'T'),(1,-1,'T'),(0,-1,'F'),(0,-2,'T')],
      'I':[(0,0,'F'),(0,-1,'L'),(0,-2,'T')],
      'W':[(-1,0,'R'),(0,0,'B'),(1,0,'L'),(0,-1,'T'),(2,0,'F'),(2,-1,'T')]}
RISE={'A':[(-1,0,'R'),(0,0,'F'),(1,0,'L'),(0,1,'U'),(-1,1,'U'),(1,1,'U')],
      'P':[(0,0,'L'),(0,1,'F'),(0,2,'U')]}
def place(motif,ax,ay,dirn):
    cs=[(ax+dx*30,ay+dy*30*dirn if False else ay+dy*30,k) for dx,dy,k in motif]
    if any(pathdist(x,y)<50 or any(math.hypot(x-a_,y-b_)<80 for a_,b_ in SUNS) or FL.buffer(5).contains(Point(x,y)) or not (0<x<W and 0<y<H) for x,y,_ in cs): return False
    for x,y,k in cs: cell(x,y,k)
    return True
def lit_top(x):                                                         # highest lit point with black above it
    for y in range(H-1,0,-3):
        if corr.contains(Point(x,y)): return y
def lit_bottom(x):                                                      # lowest lit point (black below), above the floor
    ys=[y for y in range(0,H,3) if corr.contains(Point(x,y)) and not FL.buffer(3).contains(Point(x,y))]
    return ys[0] if ys else None
used=[]; ni=0
for r in RINGS:
    for (x0,y0),(x1,y1) in zip(r,r[1:]):
        if (x0==x1 and x0 in (0,W)) or (y0==y1 and y0 in (0,H)): continue
        L=math.hypot(x1-x0,y1-y0)
        for t in range(45,int(L)-30,105):
            px=x0+(x1-x0)*t/L; py=y0+(y1-y0)*t/L
            gx=int(px//30)*30+15
            if any(abs(gx-u)<75 and abs(py-v)<75 for u,v in used): continue
            above_black=not corr.contains(Point(px,py+8)); ok=False
            if above_black: gy=int((py-8)//30)*30+15; ok=place(list(HANG.values())[ni%3],gx,gy,1)
            else: gy=int((py+8)//30)*30+15; ok=place(list(RISE.values())[ni%2],gx,gy,1)
            if ok: used.append((gx,gy)); ni+=1
print('clusters',ni)
# ---- L4c lit-band machinery + light: big rusty gears behind, dots, small saws; only in open lit space
GE=[]
for d_,x,y in cand:
    if d_>60 and all(math.hypot(x-a_,y-b_)>140 for a_,b_ in GE+SUNS): GE.append((x,y))
    if len(GE)==5: break
for i,(x,y) in enumerate(GE):
    ob(s=('d_cogwheel_02','d_cogwheel_03','d_wheel_02')[i%3],x=x,y=y,sc=(1.6,1.2,1.3)[i%3],rot=i*20,base=RUST,op=.75,z=2.3)
    ob(s='d_cogwheel_04',x=x+(40 if i%2 else -40),y=y+30,sc=.6,base=PALE,glow=GOLD,z=3.6)         # small bright saw meshing with it
for gx in range(30,W,60):
    for gy in range(30,H,60):
        x=gx+(30 if (gy//60)%2 else 0)
        if corr.contains(Point(x,gy)) and pathdist(x,gy)>35 and not FL.buffer(10).contains(Point(x,gy)) and all(math.hypot(x-a_,gy-b_)>70 for a_,b_ in SUNS):
            ob(s='d_ball_01',x=x,y=gy,sc=.16,base=PALE,z=3.3); ob(s='d_ball_01',x=x,y=gy,sc=.34,base=ORGL,op=.45,z=3.29)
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
# ---- L6 lanterns hang from where a black region ends above a lit band; small saws sit on band edges
def first_lit_below_top(x):
    for y in range(H-1,0,-3):
        if corr.contains(Point(x,y)): return y
    return None
for x in (105,345,615):
    t=first_lit_below_top(x)
    if t is None: continue
    yl=t-60
    if pathdist(x,yl)<60: continue
    for yy in range(t+10,yl+20,-16): ob(s='d_03_chain_01',x=x,y=yy,base=GOLD,z=4.4)
    ob(s='lightsquare_05_brick03',x=x,y=yl,base=ORG,z=4.5); ob(s='lightsquare_02_01',x=x,y=yl,base=GOLD,glow=ORGL,z=4.6)
    ob(s='d_ball_08',x=x,y=yl-30,rot=180,sc=.75,base=GOLD,z=4.55); ob(s='d_ball_08',x=x,y=yl-28,rot=180,sc=.55,base=BLK,z=4.56)
for x in (225,495,675):
    t=first_lit_below_top(x)
    if t and pathdist(x,t)>40: ob(s='d_cogwheel_04',x=x,y=t-6,sc=.8,base=PALE,glow=GOLD,z=3.6)
for k in range(0,len(PATH),9):
    x,y=PATH[k]; air=not FL.buffer(4).contains(Point(x,y-16))
    if air and k%18==0: ob(s='d_ball_04',x=round(x),y=round(y)+40,sc=.5,base=GOLD,z=4.7); ob(s='d_ball_04',x=round(x),y=round(y)+40,sc=.36,base=BLK,z=4.71)
    if k%27==0: ob(s='lightsquare_01_05_color',x=round(x)-6,y=round(y)-4,sc=.1,base=(140,240,255),op=.9,add=1,z=6)
for (a,b,c_,d) in RT['hazards']: ob(s='spike_01',x=(a+c_)/2,y=45,base=BLK,glow=GOLD,z=7)
OX,OY=RT['orb']; ob(s='ring_01',x=OX,y=OY,base=(255,230,0),glow=(255,200,0),z=7)
cv2.imwrite('fw.png',g.render(O,W,H,((0,0,0),(0,0,0)))); print('objects',len(O),'types',len({o['s'] for o in O}))
