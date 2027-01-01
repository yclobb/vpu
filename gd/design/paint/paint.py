"""Painter order, no random(): STAGE 1 value masses, 2 + structure outlines (near-black interiors), 3 + detail with reasons."""
import sys,json,math,cv2,numpy as np; sys.path.insert(0,'../../tools'); import gdrender as g; from masses import mass
from shapely.geometry import Polygon
STAGE=int(sys.argv[1]); RT=json.load(open('route.json')); W,H=720,420
BLK=(0,0,0); NB=(14,2,12); M2,M3,M4,HOT=(200,40,160),(255,90,200),(255,170,230),(255,240,250)
O=[]; ob=lambda **k: O.append(k)
def seg(x0,y0,x1,y1,col,op=1,z=5,glow=None,thick=True):
    L=math.hypot(x1-x0,y1-y0); ob(s='blockOutlineThick_01' if thick else 'blockOutline_02',x=(x0+x1)/2,y=(y0+y1)/2,rot=-math.degrees(math.atan2(y1-y0,x1-x0)),sx=L/30,base=col,op=op,glow=glow,z=z)
def outline(poly,col,glow,z,thick=True,op=1):
    for a,b in zip(poly,poly[1:]+poly[:1]): seg(*a,*b,col,op,z,glow,thick)
def inset(P,d):
    """grid inset for 0/45/90-degree polygons: each edge's line moves inward by d whole units along an axis, so corners stay whole."""
    n=len(P); cw=Polygon(P).exterior.is_ccw; lines=[]
    for i in range(n):
        (x0,y0),(x1,y1)=P[i],P[(i+1)%n]; dx,dy=x1-x0,y1-y0
        nx,ny=(-dy,dx) if cw else (dy,-dx)                       # inward normal (unnormalised)
        sx=(nx>0)-(nx<0); sy=(ny>0)-(ny<0)
        if dx==0: lines.append(('v',x0+sx*d))                      # x = c
        elif dy==0: lines.append(('h',y0+sy*d))                    # y = c
        else: m=dy//dx if abs(dx)==abs(dy) else dy/dx; lines.append(('d',m,(y0+sy*d)-m*x0))   # y = m x + c, shifted d vertically
    def meet(a,b):
        if a[0]=='v' and b[0]=='h': return (a[1],b[1])
        if a[0]=='h' and b[0]=='v': return (b[1],a[1])
        if a[0]=='v': return (a[1],b[1]*a[1]+b[2])
        if b[0]=='v': return (b[1],a[1]*b[1]+a[2])
        if a[0]=='h': return ((a[1]-b[2])/b[1],a[1])
        if b[0]=='h': return ((b[1]-a[2])/a[1],b[1])
        x=(b[2]-a[2])/(a[1]-b[1]); return (x,a[1]*x+a[2])
    return [meet(lines[i-1],lines[i]) for i in range(n)]
# ---------- STAGE 1: value masses. Black = boundary. Two diagonal bands frame a lit middle that rises toward the sun.
floor=[(0,0),(0,60),(180,60),(180,30),(270,30),(270,90),(390,90),(390,30),(540,30),(540,150),(630,150),(630,90),(720,90),(720,0)]   # route (simulated)
ceilL=[(0,420),(0,240),(60,240),(240,420)]                          # band 1: thick diagonal down-left, frames the start
ceilR=[(360,420),(510,270),(720,270),(720,420)]                     # band 2: diagonal toward chip B, the eye slides down it to the landing
for m in (floor,ceilL,ceilR): O.extend(mass(m,fill=BLK,line=BLK,glow=False,z=4))
SUN=(300,330)
MID=[(60,60),(120,60),(330,270),(270,270)]                             # mid-ground beam rooted on the start floor, rising to the sun (leads the eye up)
for m in (MID,): O.extend(mass(m,fill=(8,0,8),line=BLK,glow=False,z=3))                                                       # light source in the open top-middle gap between the bands
if STAGE>=1:
    for k,o_ in ((6,.10),(4.2,.14),(2.8,.18),(1.8,.22)): ob(s='d_circle_02',x=SUN[0],y=SUN[1],sc=k,base=M3,op=o_,add=1,z=1)   # light falloff from the sun
# ---------- STAGE 1b: background architecture (Path of Pain mechanism: layered architecture behind the route makes it a PLACE)
if STAGE>=1:
    ARCH=[[(0,60),(0,240),(30,270),(90,270),(120,240),(120,60)],          # left arch frame, rooted on the floor, under band 1
          [(420,30),(420,270),(480,330),(540,270),(540,30)],              # pointed arch behind the orb (replaces the plain tower)
          [(630,90),(630,180),(660,210),(690,210),(720,180),(720,90)]]    # right arch on the exit floor, clear of band 2
    for P in ARCH:
        outline(P,M2,None,2.5,op=.55)                                        # outline only: interiors empty so the light passes (Lucas's fill rule)
        xs=[p[0] for p in P]; cx=(min(xs)+max(xs))/2; yb=min(p[1] for p in P); yt=max(p[1] for p in P)-30
        seg(cx,yb,cx,yt,M2,.35,2.45,None,thick=False)                        # centre column line: reads as an arch/window frame
        ip=inset(P,12)
        outline(ip,M2,None,2.5,thick=False,op=.45)                          # inner frame line
# ---------- STAGE 2: structure outlines designed first; interiors near-black low opacity
if STAGE>=2:
    A=[(270,90),(390,90),(390,30),(270,30)]                         # chip A: the first landing, a clean slab so the top reads as floor
    B=[(540,150),(630,150),(630,30),(540,30)]                       # chip B: tower rising out of the pit = second landing
    PEND=[(150,330),(210,390),(210,330),(180,300)]                  # pendant rooted in band 1's diagonal edge, points down-left at the start
    TOW=[(420,30),(510,30),(510,240),(465,285),(420,240)]           # mid-ground tower behind the orb: gives the orb a backdrop, dimmer
    for P,z,op in ((A,5,1),(B,5,1),(PEND,5,1)):
        O.extend(mass(P,fill=NB,line=NB,glow=False,z=z-.1)) if P!=TOW else O.extend(mass(P,fill=(95,18,78),line=NB,glow=False,z=z-.1))
        n0=len(O); outline(P,M3 if op==1 else M2,None,z-.02,op=.45*op)
        for o in O[n0:]: o['sy']=3.2; o['add']=1                                   # soft hot band under the rim (the light lives in the outline)
        n0=len(O); outline(P,M3 if op==1 else M2,None,z-.01,op=.7*op)
        for o in O[n0:]: o['sy']=1.8; o['add']=1
        outline(P,HOT if op==1 else M3,M3,z,op=op)
        for (vx,vy) in P: ob(s='lightsquare_01_05_color',x=vx,y=vy,sc=.11,base=HOT if op==1 else M3,op=op,z=z+.01)   # corner caps close the joins
# ---------- STAGE 3: detail, each with a reason
if STAGE>=3:
    for P in (A,B,PEND): outline(inset(P,6),M2,None,5.1,thick=False,op=.8)          # double rim: Flamewall's inner trim, makes the rim read as a frame
    for i,y in enumerate((75,135)):                                              # tower windows in one column: architecture, aligned (not scattered)
        ob(s='lightsquare_01_05_color',x=480,y=y,sc=.35,base=M2,op=.6,z=2.6); ob(s='blockOutline_01',x=480,y=y,sc=.6,base=M3,glow=M2,op=.7,z=2.61)
    # thorns along the black bands' lit-facing edges only (boundary reads as dangerous where light hits it); fixed spacing and alternation
    from shapely.geometry import Point
    for band,(x0,y0),(x1,y1) in ((ceilL,(60,240),(240,420)),(ceilR,(360,420),(510,270)),(ceilR,(510,270),(720,270))):
        L=math.hypot(x1-x0,y1-y0); ux,uy=(x1-x0)/L,(y1-y0)/L; nx,ny=uy,-ux
        if Polygon(band).contains(Point((x0+x1)/2+nx*4,(y0+y1)/2+ny*4)): nx,ny=-nx,-ny     # point thorns into the air
        rot=round(math.degrees(math.atan2(nx,ny)))
        steps=int(max(abs(x1-x0),abs(y1-y0))//30)                    # one thorn per block step: whole-unit positions on 0/45 edges
        ox,oy=round(nx*8),round(ny*8)
        for k in range(steps):
            fx=(x1-x0)/steps; fy=(y1-y0)/steps; v=('d_spikes_02','d_spikes_03')[k%2]; sc=(.55,.45)[k%2]
            ob(s=v,x=int(x0+fx*(k+.5)+ox),y=int(y0+fy*(k+.5)+oy),rot=rot,sc=sc,base=BLK,z=4.2)
    # the sun: filled bright disc (brightest thing = focal), black blade rim, dark wheel
    ob(s='d_circle_02',x=SUN[0],y=SUN[1],sc=.95,base=HOT,glow=None,z=1.5); ob(s='blade_01',x=SUN[0],y=SUN[1],sc=1.05,quad=1,base=BLK,z=1.51)
    ob(s='d_cartwheel_01',x=SUN[0],y=SUN[1],sc=.75,quad=1,base=(40,6,34),z=1.52); ob(s='d_circle_02',x=SUN[0],y=SUN[1],sc=.15,base=HOT,z=1.53)
    # air deco follows the flow: small diamonds on the simulated arc into the orb and off it (guides the eye along the route)
    P=RT['path']; OX,OY=RT['orb']
    for x,y,gr in P[::9]:
        if not gr and 380<x<560 and y>110: ob(s='lightsquare_01_05_color',x=round(x),y=round(y),rot=45,sc=.12,base=HOT,op=.8,add=1,z=6)
# gameplay
for (a,b,c_,d) in RT['hazards']: ob(s='spike_01',x=(a+c_)/2,y=45,base=(255,255,255),glow=(255,255,255),z=7)
OX,OY=RT['orb']; ob(s='ring_01',x=OX,y=OY,base=(255,230,0),glow=(255,200,0),z=7)
img=g.render(O,W,H,((190,50,140),(70,10,55))); cv2.imwrite(f'stage{STAGE}.png',img); print('stage',STAGE,'objects',len(O))
