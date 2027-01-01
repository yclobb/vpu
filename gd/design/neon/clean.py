"""Clean neon glow (Lucas 12-27: no irregular positions, no overlapping blocks, 1 object per element instead of 8).
Rules enforced by asserts: every x/y on a 15-unit grid, structure rectangles never overlap (touching is fine),
each element = a fixed small set of objects: block = base + 1 outline per nest level; triangle = 1 outline per nest + core."""
import sys; sys.path.insert(0,'../../tools'); import gdrender as g, cv2, numpy as np
HOT=(245,200,255); COL=(165,55,255); DIM=(95,30,170); CORE=(255,120,220); BASE=(16,3,28)
O=[]; RECTS=[]
def ob(**k):
    assert k['x']%7.5==0 and k['y']%7.5==0, ('off grid',k['s'],k['x'],k['y']); O.append(k)
def block(i,j,w,h):
    """grid block at cell (i,j), w x h blocks. Nested outlines at exact 15-unit insets until the smaller side runs out."""
    x0,y0=i*30,j*30; R=(x0,y0,x0+w*30,y0+h*30)
    for r in RECTS: assert R[0]>=r[2] or R[2]<=r[0] or R[1]>=r[3] or R[3]<=r[1], ('overlap',R,r)
    RECTS.append(R); cx,cy=x0+w*15,y0+h*15
    ob(s='lightsquare_01_05_color',x=cx,y=cy,sx=w,sy=h,base=BASE,z=1)
    k=0
    while w*30-30*k>0 and h*30-30*k>0:                          # nested frames at exact 15-unit insets, built from ONE edge piece type
        d=15*k; ob(s='lightsquare_01_05_color',x=cx,y=cy,sx=w-k,sy=h-k,base=((80,22,150),(45,12,88),(24,6,46),(14,3,26))[min(k,3)],z=1+k*.1)
        frame(x0+d,y0+d,x0+w*30-d,y0+h*30-d,(HOT,COL,DIM,DIM)[min(k,3)],(1,.9,.6,.4)[min(k,3)],2+k*.1,k<2)
        k+=1
def frame(x0,y0,x1,y1,c,op,z,gl):
    """outline from lightsquare_02_02 (one cell's top line), unscaled so every frame has the same line weight"""
    for x in range(int(x0)+15,int(x1),30):
        ob(s='lightsquare_02_02',x=x,y=y1-15,rot=0,base=c,glow=COL if gl else None,op=op,z=z)
        ob(s='lightsquare_02_02',x=x,y=y0+15,rot=180,base=c,glow=COL if gl else None,op=op,z=z)
    for y in range(int(y0)+15,int(y1),30):
        ob(s='lightsquare_02_02',x=x0+15,y=y,rot=-90,base=c,glow=COL if gl else None,op=op,z=z)
        ob(s='lightsquare_02_02',x=x1-15,y=y,rot=90,base=c,glow=COL if gl else None,op=op,z=z)
def tri(i,j,w):
    """triangle w blocks wide standing on cell row j: nested outlines share the base line; small core on the base."""
    x0,y0=i*30,j*30; cx=x0+w*15
    for k,f in enumerate((1,.5)):
        s=w*f; ob(s='colorSpike_01',x=cx,y=y0+15*s,sc=s,base=(HOT,COL)[k],glow=COL,z=3+k*.1)
    ob(s='d_ball_08',x=cx,y=y0+7.5*w,sc=w*.5,base=CORE,op=.85,z=3.05)   # core = the inner triangle filled
def fade(x0,x1,h):
    sy=h/13; O.append(dict(s='d_gradient_06',x=(x0+x1)/2,y=21*sy/2-sy,sx=(x1-x0)/15.5+.5,sy=sy,base=(0,0,0),z=100))
# my layout: a 3x3 hall flanked by two 1x2 towers; a 1x1 keep on the hall's centre; triangles crown the towers, the keep and the hall's shoulders
block(0,0,1,2); block(1,0,3,3); block(4,0,1,2); block(2,3,1,1)
tri(0,2,1); tri(4,2,1); tri(2,4,1); tri(1,3,1); tri(3,3,1)
fade(-15,165,70); O.append(dict(s='lightsquare_01_05_color',x=75,y=3,sx=6,sy=.2,base=(0,0,0),z=101))   # base edge sinks fully
im=g.render(O,150,180,((0,0,0),(0,0,0))); cv2.imwrite('clean.png',im)
print('objects',len(O),'types',sorted({o['s'] for o in O}))
