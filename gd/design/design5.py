import sys,random,cv2; sys.path.insert(0,'../tools'); import gdrender as g; from masses import mass,thorns,contour,debris
from shapely.geometry import Polygon,Point
W,H=720,420; random.seed(5)
R0,R1,R2,R3,R4,R5=(3,6,16),(14,34,80),(30,80,160),(60,150,235),(150,225,255),(235,250,255)
floor=[(0,0),(0,60),(30,90),(90,90),(90,120),(120,120),(180,60),(210,60),(240,30),(300,30),(330,60),(450,180),(480,180),(510,150),(570,150),(600,120),(630,120),(660,90),(720,90),(720,0)]
ceilL=[(0,420),(0,270),(90,270),(240,420)]; ceilR=[(480,420),(600,300),(720,300),(720,420)]
O=[]
# L1 far background: full-height brick columns (alternating strength) + beams + light from below
for i,x in enumerate(range(0,720,60)):
    op=.55 if i%2 else .3
    for y in range(0,420,30): O.append(dict(s='d_square_02',x=x+30,y=y+15,base=R1,op=op,z=1))
    O.append(dict(s='blockOutline_02',x=x,y=210,rot=90,sx=14,base=R2,op=.55,z=1.05))
for y in (100,200,310): O.append(dict(s='blockOutlineThick_01',x=360,y=y,sx=24,base=R2,op=.5,z=1.06))
O.append(dict(s='d_gradient_01',x=360,y=60,sc=12,rot=180,base=R3,op=.25,add=1,z=1.1))
for bx in (130,380,640): O.append(dict(s='d_gradient_c_01',x=bx,y=210,rot=45,sx=2.2,sy=14,base=R3,op=.13,add=1,z=1.12))   # diagonal light bands
# L2 framed rectangles (motif 2), denser, + glow dots
for j,y in enumerate(range(60,420,80)):
    for x in range(30+(40 if j%2 else 0),720,80):
        O.append(dict(s='d_square_03_01',x=x+random.uniform(-4,4),y=y,sc=.45,base=R3,op=.4,add=1,z=1.5))
air=Polygon(floor).union(Polygon(ceilL)).union(Polygon(ceilR))
n=0
while n<45:
    x,y=random.uniform(5,715),random.uniform(5,415)
    if air.buffer(6).contains(Point(x,y)): continue
    s=random.choice([.05,.07,.1]); O+=[dict(s='d_circle_02',x=x,y=y,sc=s,base=R5,op=.9,add=1,z=1.6),dict(s='d_circle_02',x=x,y=y,sc=s*3.5,base=R3,op=.12,add=1,z=1.59)]; n+=1
# L3 suns (motif 1)
for sx,sy,sc in ((95,175,1.0),(625,235,1.25),(400,350,.7)):
    O+=[dict(s='d_circle_02',x=sx,y=sy,sc=2.4*sc,base=R3,op=.10,add=1,z=2),dict(s='d_circle_02',x=sx,y=sy,sc=1.5*sc,base=R3,op=.16,add=1,z=2.01),
        dict(s='d_circle_02',x=sx,y=sy,sc=.85*sc,base=R4,z=2.02),
        dict(s='d_cartwheel_01',x=sx,y=sy,sc=.75*sc,quad=1,base=R0,z=2.04),dict(s='d_circle_02',x=sx,y=sy,sc=.12*sc,base=R5,z=2.05)]
# L4 dark thorny masses + interior detail (inset contours, debris)
for m,sd in ((floor,1),(ceilL,2),(ceilR,3)):
    O+=mass(m,fill=R0,line=R0,glow=False,z=4); O+=[dict(**t,sc2=1) for t in []]
    for t in thorns(m,seed=sd,step=55): t['sc']*=1.35; O.append(t)
    O+=contour(m,14,R2,.7)+contour(m,34,R1,.8)+debris(m,R2,n=int(Polygon(m).exterior.length//45),seed=sd)
# L4b bright staircase route + hanging lanterns (motif 3)
VR=random.Random(11)
def lblock(x,y,v=None):
    v=VR.randrange(5) if v is None else v
    o=[dict(s='lightsquare_01_05_color',x=x,y=y,base=R4,z=5),dict(s='blockOutline_01',x=x,y=y,base=R5,glow=R3,z=5.2)]
    if v==0: o.append(dict(s='blockOutline_01',x=x,y=y,sc=.62,base=R0,z=5.1))                                   # inset square
    if v==1: o+=[dict(s='lighttriangle_01_02_color',x=x,y=y,sc=.8,base=R0,fx=VR.random()<.5,z=5.1)]               # diagonal split
    if v==2: c=VR.choice([(-1,-1),(1,-1),(-1,1),(1,1)]); o+=[dict(s='lightsquare_01_05_color',x=x+c[0]*8,y=y+c[1]*8,sc=.38,base=R0,z=5.1),
               dict(s='blockOutline_02',x=x-c[0]*3,y=y+c[1]*1,sx=.55,base=R0,z=5.1),dict(s='blockOutline_02',x=x+c[0]*1,y=y-c[1]*3,rot=90,sx=.55,base=R0,z=5.1)]  # corner square + L
    if v==3: o+=[dict(s='blockOutline_02',x=x,y=y+6,sx=.7,base=R0,z=5.1),dict(s='blockOutline_02',x=x,y=y-6,sx=.7,base=R0,z=5.1),dict(s='lightsquare_01_05_color',x=x,y=y,sc=.12,base=R0,z=5.1)]  # bars + dot
    if v==4: o+=[dict(s='blockOutline_01',x=x,y=y,sc=.62,base=R0,z=5.1),dict(s='lightsquare_01_05_color',x=x,y=y,sc=.22,rot=45,base=R0,z=5.1)]   # inset + diamond
    return o
def dtri(x,y,fx=0,fy=0,z=5): return [dict(s='lighttriangle_01_02_color',x=x,y=y,base=R0,fx=fx,fy=fy,z=z),dict(s='blockOutline_14',x=x,y=y,fx=fx,fy=fy,base=R4,glow=R3,z=z+.2)]
pads=[[(195,135),(225,135)],[(315,165)],[(405,225),(435,225),(465,225)]]          # 3 ledges of different length/height
for pad in pads:
    for i,(x,y) in enumerate(pad): O+=lblock(x,y)+([dtri(x,y-30,fx=1,fy=1)] and dtri(x,y-30,fx=1 if i==0 else 0,fy=1))
for ox,oy in ((270,190),(365,260)): O.append(dict(s='ring_01',x=ox,y=oy,base=(255,230,0),glow=(255,200,0),z=7))   # orbs between ledges: jump->orb->jump
for x,y in ((495,165),(525,165),(555,165),(495,195),(525,195),(495,225)): O+=lblock(x,y)
O+=dtri(555,195)+dtri(525,225)
for lx,top in ((150,330),(570,330),(660,300)):
    for y in range(255 if lx!=660 else 225,top,30): O.append(dict(s='d_chain_02',x=lx,y=y+15,base=R2,z=4.9))
    yb=255 if lx!=660 else 225; O+=lblock(lx,yb-15)+dtri(lx,yb-45,0,1)
# L5 diamonds + orb + spikes
for x,y in ((120,150),(470,270),(600,210),(690,165)):
    O+=[dict(s='lightsquare_01_05_color',x=x,y=y,rot=45,sc=.4,base=R0,z=6),dict(s='blockOutline_01',x=x,y=y,rot=45,sc=.42,base=R4,glow=R3,z=6.1)]
for x in (225,255,285): O.append(dict(s='spike_01',x=x,y=45,base=R5,glow=R3,z=6))
O.append(dict(s='ring_01',x=150,y=120,base=(255,230,0),glow=(255,200,0),z=7))
cv2.imwrite(sys.argv[1],g.render(O,W,H,((30,85,170),(12,35,90)))); print('objects:',len(O))
