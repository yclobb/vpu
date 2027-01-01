"""Glow-level look (from 9 glow screens): dark bg, colour from glowing objects, screen full top to bottom (towers hang / rise),
outline-first structures with near-black interiors, bg structure copies, light streaks, gears, chains, spike tips, path particles. No random()."""
import sys,json,math,cv2,numpy as np; sys.path.insert(0,'../../tools'); import gdrender as g; from masses import mass
STAGE=int(sys.argv[1]); RT=json.load(open('route.json')); W,H=720,420
BLK=(0,0,0); NB=(12,2,10); M1,M2,M3,M4,HOT=(60,8,50),(170,30,135),(255,80,200),(255,160,230),(255,235,250); CY=(90,230,255)
PATH=[(x,y) for x,y,_ in RT['path']]
def top_of_path(x0,x1): return max([y for x,y in PATH if x0-20<=x<=x1+20] or [200])
O=[]; ob=lambda **k: O.append(k)
def seg(x0,y0,x1,y1,col,op=1,z=5,glow=None,thick=True,add=0):
    L=math.hypot(x1-x0,y1-y0); ob(s='blockOutlineThick_01' if thick else 'blockOutline_02',x=(x0+x1)/2,y=(y0+y1)/2,rot=-math.degrees(math.atan2(y1-y0,x1-x0)),sx=L/30,base=col,op=op,glow=glow,z=z,add=add)
def outline(P,col,glow,z,thick=True,op=1):
    for a,b in zip(P,P[1:]+P[:1]): seg(*a,*b,col,op,z,glow,thick)
def tower(x0,x1,y_root,y_tip,hang,z=5,op=1,typ=0,col=M4):
    """outline first: a pillar from its root (ceiling or floor) to a 45-degree point; near-black interior; panel lines + windows inside."""
    w=x1-x0; c=(x0+x1)//2; d=-1 if hang else 1; tipb=y_tip-d*(w//2)          # where the point starts
    P=[(x0,y_root),(x0,tipb),(c,y_tip),(x1,tipb),(x1,y_root)]
    O.extend(mass(P,fill=NB,line=None,z=z-.2))
    outline(P,col,M3 if op>.6 else None,z,op=op)
    if STAGE<3: return
    lo,hi=sorted((y_root,tipb)); step=(30,60,45)[typ%3]
    y=lo+step if not hang else hi-step
    while lo+15<y<hi-15:                                                    # panel dividers at a fixed rhythm per tower type
        seg(x0+6,y,x1-6,y,M2,op*.8,z+.1,None,thick=False)
        if typ%3!=1: ob(s='blockOutline_01',x=c,y=y-d*step//2,sc=.4,base=M3,glow=M2 if op>.6 else None,op=op*.9,z=z+.1)   # window in each panel
        y+=-step if hang else step
floor=[(0,0),(0,60),(180,60),(180,30),(270,30),(270,90),(390,90),(390,30),(540,30),(540,150),(630,150),(630,90),(720,90),(720,0)]
# ---- STAGE 1: dark bg; light streaks; dim background structures (depth)
for i,x in enumerate(range(12,720,37)):                                     # vertical light streaks, lengths in a fixed 4-step rhythm
    L=(120,210,90,160)[i%4]; y0=(300,40,200,120)[i%4]; seg(x,y0,x,y0+L,M3,.35,1.0,None,thick=False,add=1)
for i,x in enumerate(range(0,720,75)):                                      # bg towers: smaller, dim, alternating hang/rise
    hang=i%2==0; w=36
    if hang: tower(x,x+w,420,260-(i%3)*30,True,z=1.5,op=.55,typ=i,col=M3)
    else: tower(x+20,x+20+w,0,150+(i%3)*30,False,z=1.5,op=.55,typ=i,col=M3)
# ---- STAGE 2: foreground structures (outline first): hanging towers above the path, floor structures = the route solids
if STAGE>=2:
    def piece(P,z=5,lit=False):
        O.extend(mass(P,fill=NB,line=None,z=z-.2)); outline(P,M4,M3,z)
        if lit and STAGE>=3:                                                # lit core: a framed glowing square, the light Flamewall puts INSIDE some blocks
            xs=[p[0] for p in P]; ys=[p[1] for p in P]; cx=(min(xs)+max(xs))//2; cy=(min(ys)+max(ys))//2
            ob(s='lightsquare_01_05_color',x=cx,y=cy,sc=.7,base=M3,add=1,z=z+.1); ob(s='blockOutline_01',x=cx,y=cy,sc=.8,base=HOT,glow=M3,z=z+.15)
    # ceiling: varied shapes in a fixed A-B-C-A rhythm (banner / stepped block / T with a hanging square), clearance above the path kept
    xs=[(0,60),(75,165),(180,240),(255,345),(360,420),(435,525),(540,600),(615,705)]
    for i,(x0,x1) in enumerate(xs):
        lim=top_of_path(x0,x1)+60; k=i%3
        if k==0: tower(x0,x1,420,max(lim+30,lim+(i%2)*60),True,z=5,typ=i)
        elif k==1:                                                          # stepped block: wide top, narrower step down (reads as built, not stamped)
            y1=max(lim+60,300); y2=max(lim+30,y1-60); piece([(x0,420),(x0,y1),(x0+30,y1),(x0+30,y2),(x1-30,y2),(x1-30,y1),(x1,y1),(x1,420)],lit=True)
        else:                                                               # T: stem from the ceiling, a lit square hanging at its end
            c=(x0+x1)//2; y1=max(lim+60,330); piece([(c-8,420),(c-8,y1+30),(c+8,y1+30),(c+8,420)]); piece([(c-30,y1+30),(c-30,y1-30),(c+30,y1-30),(c+30,y1+30)],lit=True)
    O.extend(mass(floor,fill=NB,line=None,z=4.8)); outline(floor,M4,M3,5)
    for a,b in ((270,390),(540,630)):                                       # landings: the brightest rims (they're where you touch)
        top=dict(((270,390),(540,630))).get(a); yt=90 if a==270 else 150; seg(a,yt,b,yt,HOT,1,5.3,M3)
# ---- STAGE 3: details with reasons
if STAGE>=3:
    for i,x in enumerate((75,172,277,383,480,570,652)):                     # gears between neighbouring towers (machinery joining them), dim
        ob(s=('d_cogwheel_01','d_cogwheel_02','d_cogwheel_03')[i%3],x=x,y=395-(i%2)*25,sc=.7,base=M1,z=4.5)
    for x,y in ((30,330),(225,300),(615,310)):                               # chains with framed lanterns from the bg (depth between layers)
        for k in range(3): ob(s='chain_01',x=x,y=420-25*k-12,base=M2,op=.7,z=4.6)
        ob(s='blockOutline_01',x=x,y=420-75-15,sc=.6,base=M4,glow=M3,z=4.7); ob(s='lightsquare_01_05_color',x=x,y=420-90,sc=.35,base=M3,z=4.69)
    for k in range(0,len(PATH),7):                                          # particles trailing the path (flow)
        x,y=PATH[k]
        if k%14==0: ob(s='lightsquare_01_05_color',x=round(x),y=round(y)-18,sc=.1,base=CY,op=.8,add=1,z=6)
    for x in range(15,720,30): ob(s='d_spikes_03',x=x,y=8,sc=.4,fx=(x//30)%2,base=BLK,z=6.5)   # black grass silhouette along the bottom edge
for (a,b,c_,d) in RT['hazards']: ob(s='spike_01',x=(a+c_)/2,y=45,base=(255,255,255),glow=(255,255,255),z=7)
OX,OY=RT['orb']; ob(s='ring_01',x=OX,y=OY,base=(255,230,0),glow=(255,200,0),z=7)
cv2.imwrite(f'gl{STAGE}.png',g.render(O,W,H,((22,4,20),(8,1,8)))); print('stage',STAGE,'objects',len(O))
