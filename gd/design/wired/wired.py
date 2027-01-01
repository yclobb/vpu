import sys,json,math,cv2,numpy as np; sys.path.insert(0,'../../tools'); import gdrender as g; from masses import mass,contour
from shapely.geometry import Polygon,Point,LineString
W,H=720,420; RT=json.load(open('route.json'))
BOARD=(16,12,34); CU1,CU2,CU3=(105,58,26),(165,95,40),(240,160,80)     # copper ramp: dead / wire / bright
SIG,SIGB=(60,210,255),(200,245,255)                                   # powered (interactive) colour
floor=[(0,0),(0,60),(180,60),(180,30),(270,30),(270,90),(390,90),(390,30),(540,30),(540,150),(630,150),(630,90),(720,90),(720,0)]
ceil=[(0,420),(0,330),(90,330),(150,270),(240,270),(240,300),(390,300),(450,360),(600,360),(660,300),(720,300),(720,420)]
O=[]
def line(x0,y0,x1,y1,col,op=1,z=3,glow=None,thick=False):
    L=math.hypot(x1-x0,y1-y0)
    return dict(s='blockOutlineThick_01' if thick else 'blockOutline_02',x=(x0+x1)/2,y=(y0+y1)/2,rot=-math.degrees(math.atan2(y1-y0,x1-x0)),sx=L/30,base=col,op=op,glow=glow,z=z)
def node(x,y,col,sc=.09,z=3.2,ring=False):
    return [dict(s='d_circle_02',x=x,y=y,sc=sc,base=col,z=z)]+([dict(s='d_circle_01',x=x,y=y,sc=sc*2.2,base=col,op=.8,z=z)] if ring else [])
# 1 dead background circuits: bundles on the 30-grid, dim copper, no glow (old wiring of the board)
for i,(x0,y0,dx,dy,n) in enumerate([(0,120,1,1,3),(330,150,1,0,4),(600,180,1,1,2),(60,240,1,0,3),(480,240,1,-1,3),(150,330,1,0,2)]):
    for k in range(n):
        off=k*9; L=90+30*(i%3)
        x1,y1=x0+dx*L,y0+dy*L
        O.append(line(x0,y0+off,x1,y1+off,CU1,1,z=1)); O+=node(x1,y1+off,CU1,.05,z=1.1)
for x in range(30,720,60):                                            # faint board grid
    O.append(line(x,0,x,420,CU1,.35,z=.9))
for y in range(30,420,60): O.append(line(0,y,720,y,CU1,.35,z=.9))
# 1b atmosphere: warm copper haze rising from the floor, cool light from the core side, distant out-of-focus lights
for bx,by,bs,bc in ((420,140,1.4,SIG),(600,230,1.0,CU3),(300,210,.8,CU3),(690,150,1.6,SIG),(520,110,.7,SIG),(240,240,1.1,(160,90,255)),(60,250,.9,CU3)):
    O.append(dict(s='d_circle_02',x=bx,y=by,sc=bs,base=bc,op=.09,add=1,z=.85))
# 2 the core: power source (rotor + rings + halo)
CX,CY=135,180
O+=[dict(s='d_circle_02',x=CX,y=CY,sc=3.2,base=SIG,op=.10,add=1,z=2),dict(s='d_circle_02',x=CX,y=CY,sc=1.9,base=SIG,op=.18,add=1,z=2.01),dict(s='d_circle_02',x=CX,y=CY,sc=1.25,base=SIG,op=.25,add=1,z=2.015),
    dict(s='d_circle_01',x=CX,y=CY,sc=1.05,base=CU2,z=2.02),dict(s='d_circle_02',x=CX,y=CY,sc=.8,base=BOARD,z=2.03),
    dict(s='d_cartwheel_01',x=CX,y=CY,sc=.8,quad=1,base=CU3,glow=CU2,z=2.04),dict(s='d_circle_02',x=CX,y=CY,sc=.25,base=SIGB,glow=SIG,z=2.05),
    dict(s='d_circle_01',x=CX,y=CY,sc=.32,base=SIG,z=2.06),dict(s='d_circle_01',x=CX,y=CY,sc=1.35,base=SIG,op=.6,glow=SIG,z=2.07),
    dict(s='d_circle_02',x=CX,y=CY,sc=.45,base=SIG,op=.5,add=1,z=2.08)]
for a in range(0,360,30):                                   # short rays = the core's output pins
    import math as _m; r0,r1=56,70; O.append(line(CX+r0*_m.cos(_m.radians(a)),CY+r0*_m.sin(_m.radians(a)),CX+r1*_m.cos(_m.radians(a)),CY+r1*_m.sin(_m.radians(a)),CU3,1,z=2.09,glow=CU2,thick=True))
# 3 powered traces: core -> every interactive thing (orb, chip A top, chip B top, end floor). Bright, glowing, nodes at bends.
OX,OY=RT['orb']
paths=[[(CX,CY),(CX,240),(420,240),(OX-20,OY+5)],            # orb
       [(CX+40,CY-30),(225,120),(262,120),(262,85)],           # chip A side socket
       [(CX,CY+55),(CX,255),(510,255),(532,233),(532,145)],     # chip B side socket
       [(CX-40,CY-30),(90,120),(90,75)]]                       # start floor
for p in paths:
    for (a,b),(c_,d) in zip(p,p[1:]): O.append(line(a,b,c_,d,CU3,1,z=2.5,glow=CU2,thick=True))
    for (a,b) in p[1:-1]: O+=node(a,b,CU3,.07,z=2.6)
    O+=node(*p[-1],SIGB,.1,z=2.7,ring=True)
    tot=sum(math.hypot(c_-a,d-b) for (a,b),(c_,d) in zip(p,p[1:])); t=25.0
    while t<tot:                                          # signal pulses every 45 units along the powered trace
        acc=0
        for (a,b),(c_,d) in zip(p,p[1:]):
            L=math.hypot(c_-a,d-b)
            if acc+L>=t: f=(t-acc)/L; O+=[dict(s='d_circle_02',x=a+(c_-a)*f,y=b+(d-b)*f,sc=.07,base=SIGB,add=1,z=2.8),dict(s='d_circle_02',x=a+(c_-a)*f,y=b+(d-b)*f,sc=.15,base=SIG,op=.3,add=1,z=2.79)]; break
            acc+=L
        t+=45
O+=[dict(s='d_circle_01',x=OX,y=OY,sc=.75,base=SIG,op=.9,glow=SIG,z=6.5)]   # orb socket ring
# 4 masses: board-black fill; walkable tops = powered cyan line; other edges = copper line + pins (chip-package legs)
def edges(poly):
    P=Polygon(poly)
    for (x0,y0),(x1,y1) in zip(poly,poly[1:]+poly[:1]):
        L=math.hypot(x1-x0,y1-y0); ux,uy=(x1-x0)/L,(y1-y0)/L; nx,ny=uy,-ux
        if P.contains(Point((x0+x1)/2+nx*3,(y0+y1)/2+ny*3)): nx,ny=-nx,-ny
        yield x0,y0,x1,y1,L,ux,uy,nx,ny
for poly in (floor,ceil):
    O+=mass(poly,fill=BOARD,line=BOARD,glow=False,z=4)
    O+=[dict(o,s='blockOutlineThick_01',glow=CU1) for o in contour(poly,4,CU2,.55,z=4.32)]
    O+=contour(poly,12,CU1,.9,z=4.3)
    # board interior = dense dead circuitry: broken inset rings, chip packages where there is room, vias
    import random; R=random.Random(len(poly))
    for ins in (24,36,48,60,72):
        for seg in contour(poly,ins,CU1,.95,z=4.3):
            if R.random()<.72: O.append(seg)
    P=Polygon(poly)
    for cx in range(30,720,75):
        for cy in range(30,420,45):
            box=Polygon([(cx-27,cy-15),(cx+27,cy-15),(cx+27,cy+15),(cx-27,cy+15)])
            if P.buffer(-8).contains(box.buffer(10)) and R.random()<.55:
                O+=[dict(s='lightsquare_01_05_color',x=cx,y=cy,sx=54/60*2,sy=30/60*2,base=(16,13,34),z=4.4),
                    line(cx-27,cy-15,cx+27,cy-15,CU2,1,z=4.45),line(cx-27,cy+15,cx+27,cy+15,CU2,1,z=4.45),line(cx-27,cy-15,cx-27,cy+15,CU2,1,z=4.45),line(cx+27,cy-15,cx+27,cy+15,CU2,1,z=4.45)]
                for k in range(4): O+=[line(cx-21+14*k,cy+15,cx-21+14*k,cy+21,CU2,1,z=4.45),line(cx-21+14*k,cy-15,cx-21+14*k,cy-21,CU2,1,z=4.45)]
                O+=node(cx-18,cy,CU3,.04,z=4.5)
            elif P.buffer(-6).contains(Point(cx,cy)) and R.random()<.5: O+=node(cx,cy,CU2,.05,z=4.35,ring=True)
    for x0,y0,x1,y1,L,ux,uy,nx,ny in edges(poly):
        if min(x0,x1)<0 or max(y0,y1)>=420 and min(y0,y1)>=420: continue
        if x0==x1 and x0 in (0,720): continue
        if y0==y1==0 or y0==y1==420: continue
        haz=any(min(x0,x1)<=(a+c_)/2<=max(x0,x1) and abs(y0-b)<2 for (a,b,c_,d) in RT['hazards'])
        walk=(ny>0.9) and not haz                            # top surface you stand on (not a spike pit)
        if walk: O+=[line(x0,y0,x1,y1,SIG,1,z=5,glow=SIG,thick=True),dict(s='d_gradient_01',x=(x0+x1)/2,y=y0+12,sx=abs(x1-x0)/30,sy=.8,base=SIG,op=.25,add=1,z=4.95)]
        else:
            O.append(line(x0,y0,x1,y1,CU2,1,z=5,glow=CU1))
            for k in range(int(L//15)):                       # pins every 15 units, 8 long, pointing out
                t=7.5+15*k; px,py=x0+ux*t,y0+uy*t
                O.append(line(px,py,px+nx*7,py+ny*7,CU2,1,z=4.9))
# 5 chips hanging from the ceiling flats (rooted: legs into the ceiling edge), each wired to the board
for cx,y_top,w in ((315,300,60),(525,360,60)):
    yb=y_top-24
    O+=[dict(s='lightsquare_01_05_color',x=cx,y=yb+12,sx=w/60*2,sy=24/30*1,base=(14,12,30),z=5.5),
        line(cx-w/2,yb,cx+w/2,yb,CU2,1,z=5.6),line(cx-w/2,yb,cx-w/2,y_top,CU2,1,z=5.6),line(cx+w/2,yb,cx+w/2,y_top,CU2,1,z=5.6)]
    for k in range(int(w//12)): O.append(line(cx-w/2+6+12*k,yb,cx-w/2+6+12*k,yb-6,CU2,1,z=5.6))
    O+=node(cx-w/4,yb+12,CU3,.06,z=5.7)+node(cx+w/4,yb+12,SIG,.06,z=5.7)
# 5b the route chips are real IC packages: bright copper body + black detail (Lucas's black-detail technique), top edge powered
def package(x0,x1,ytop,h=30):
    cx=(x0+x1)/2; w=x1-x0; yc=ytop-h/2; o=[]
    for k in range(int(w//30)): o.append(dict(s='lightsquare_01_05_color',x=x0+15+30*k,y=yc,base=CU3,glow=CU2,z=5.3))
    o+=[line(x0+6,yc-8,x1-6,yc-8,(10,6,4),1,z=5.35),line(x0+6,yc+8,x1-6,yc+8,(10,6,4),1,z=5.35)]
    for k in range(int(w//15)): o.append(dict(s='lightsquare_01_05_color',x=x0+7.5+15*k,y=yc,sc=.12,base=(10,6,4),z=5.36))
    o+=[dict(s='d_circle_01',x=x0+10,y=yc+8,sc=.07,base=(10,6,4),z=5.37)]                                  # pin-1 mark
    for k in range(int(w//15)): o.append(line(x0+7.5+15*k,ytop-h,x0+7.5+15*k,ytop-h-7,CU3,1,z=5.3))           # legs into the board
    return o
O+=package(270,390,90)+package(540,630,150)
for cx,y_top in ((315,300),(525,360)):                     # hanging chips: copper bodies too
    O+=[dict(s='lightsquare_01_05_color',x=cx-15,y=y_top-12,sy=.8,base=CU2,glow=CU1,z=5.55),dict(s='lightsquare_01_05_color',x=cx+15,y=y_top-12,sy=.8,base=CU2,glow=CU1,z=5.55),
        line(cx-24,y_top-12,cx+24,y_top-12,(10,6,4),1,z=5.58)]
# 6 gameplay: spikes (hazard = white-hot, no glow: the only white things), yellow orb
for (a,b,c_,d) in RT['hazards']: O.append(dict(s='spike_01',x=(a+c_)/2,y=45,base=(255,255,255),z=6))
O.append(dict(s='ring_01',x=OX,y=OY,base=(255,230,0),glow=(255,200,0),z=7))
img=g.render(O,W,H,((34,18,70),(70,30,34)))   # GD gradient trigger: violet top -> warm copper near the floor
cv2.imwrite('wired.png',img)
dbg=img.copy()
for x,y,gr in RT['path'][::2]: cv2.circle(dbg,(int(x*2),int(840-y*2)),2,(0,255,0) if gr else (0,0,255),-1)
for cx in RT['clicks']: cv2.putText(dbg,'^',(int(cx*2)-5,830),0,.6,(255,255,0),2)
cv2.imwrite('wired_route.png',dbg); print('objects:',len(O))
