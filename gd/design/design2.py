import sys,random,cv2; sys.path.insert(0,'../tools'); import gdrender as g; from masses import mass,thorns
from shapely.geometry import Polygon,Point
W,H=720,420; random.seed(5)
R0,R1,R2,R3,R4,R5=(3,6,16),(14,34,80),(30,80,160),(60,150,235),(150,225,255),(235,250,255)
floor=[(0,0),(0,90),(120,90),(180,30),(330,30),(450,150),(570,150),(630,90),(720,90),(720,0)]
ceilL=[(0,420),(0,270),(90,270),(240,420)]; ceilR=[(480,420),(600,300),(720,300),(720,420)]
O=[]
# L1 far background: brick-grid columns + light from below
for i,x in enumerate(range(15,720,90)):
    y0,y1=random.choice([(30,330),(60,390),(0,300),(90,420)])
    for y in range(y0,y1,30): O.append(dict(s='d_square_02',x=x+30,y=y+15,base=R1,op=.55,z=1))
    O.append(dict(s='blockOutline_02',x=x+15,y=(y0+y1)/2,rot=90,sc=(y1-y0)/30,base=R2,op=.5,z=1.05))
O.append(dict(s='d_gradient_01',x=360,y=60,sc=12,rot=180,base=R3,op=.25,add=1,z=1.1))
# L2 mid background: framed rectangles in loose rows (motif 2) + glow dots
for y in (120,240,360):
    for x in range(45,720,120):
        x2=x+(60 if y==240 else 0)+random.uniform(-6,6)
        O.append(dict(s='d_square_03_01',x=x2,y=y,sc=.55,base=R3,op=.45,add=1,z=1.5))
air=Polygon(floor).union(Polygon(ceilL)).union(Polygon(ceilR))
n=0
while n<26:
    x,y=random.uniform(5,715),random.uniform(5,415)
    if air.buffer(6).contains(Point(x,y)): continue
    s=random.choice([.06,.08,.12]); O+=[dict(s='d_circle_02',x=x,y=y,sc=s,base=R5,op=.9,add=1,z=1.6),dict(s='d_circle_02',x=x,y=y,sc=s*3.5,base=R3,op=.12,add=1,z=1.59)]; n+=1
# L3 suns (motif 1, repeated 3x, different sizes) with layered halo
for sx,sy,sc in ((95,175,1.0),(625,235,1.25),(400,350,.7)):
    O+=[dict(s='d_circle_02',x=sx,y=sy,sc=2.4*sc,base=R3,op=.10,add=1,z=2),dict(s='d_circle_02',x=sx,y=sy,sc=1.5*sc,base=R3,op=.16,add=1,z=2.01),
        dict(s='d_circle_02',x=sx,y=sy,sc=.85*sc,base=R4,z=2.02),dict(s='blade_01',x=sx,y=sy,sc=sc,quad=1,base=R0,z=2.03),
        dict(s='d_cartwheel_01',x=sx,y=sy,sc=.75*sc,quad=1,base=R0,z=2.04),dict(s='d_circle_02',x=sx,y=sy,sc=.12*sc,base=R5,z=2.05)]
# L4 dark thorny masses (no outline: silhouette + rough spikes)
for m,sd in ((floor,1),(ceilL,2),(ceilR,3)): O+=mass(m,fill=R0,line=R0,glow=False,z=4); O+=thorns(m,seed=sd)
# L4b bright structures: light blocks with black inner frames, dark triangles with light inner lines (motif 3)
def lblock(x,y): return [dict(s='lightsquare_01_05_color',x=x,y=y,base=R4,z=5),dict(s='blockOutline_01',x=x,y=y,sc=.62,base=R0,z=5.1),dict(s='blockOutline_01',x=x,y=y,sc=1,base=R5,glow=R3,z=5.2)]
def dtri(x,y,fx=0,fy=0): return [dict(s='lighttriangle_01_02_color',x=x,y=y,base=R0,fx=fx,fy=fy,z=5),dict(s='blockOutline_14',x=x,y=y,fx=fx,fy=fy,base=R4,glow=R3,z=5.2)]
for x in (285,315,345,375): O+=lblock(x,255)
O+=dtri(285,225,1,1)+dtri(375,225,0,1)+lblock(315,225)+lblock(345,225)+dtri(315,195,1,1)+dtri(345,195,0,1)
O+=lblock(495,165)+lblock(525,165)+lblock(495,195)+dtri(525,195,0,0)
# L5 diamonds along the route (gameplay hints) + orb + spikes
for x,y in ((150,150),(210,120),(270,105),(450,255),(570,225),(690,180)):
    O+=[dict(s='lightsquare_01_05_color',x=x,y=y,rot=45,sc=.4,base=R0,z=6),dict(s='blockOutline_01',x=x,y=y,rot=45,sc=.42,base=R4,glow=R3,z=6.1)]
for x in (225,255,285): O.append(dict(s='spike_01',x=x,y=45,base=R5,glow=R3,z=6))
O.append(dict(s='ring_01',x=255,y=135,base=(255,230,0),glow=(255,200,0),z=7))
cv2.imwrite(sys.argv[1],g.render(O,W,H,((30,85,170),(12,35,90)))); print('objects:',len(O))
