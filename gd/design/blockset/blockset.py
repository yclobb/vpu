"""Glow BLOCK SET (Lucas 12-27: "i said a block design", "there are more square objects", "make this a joint or corner block").
A structure = a set of cells. Every piece is picked from the cell's neighbours, all unscaled except the corner block's concentric
copies (Darkened recipe), all on the 15-unit grid:
  edge band   blockOutlineThick_08 (straight) / _02 (mitred one end) / _03 (mitred both)  on every exposed side
  inner ring  blockOutline_02 tiled along the outline inset 15 u (cell centres), second ring inset 30 u (cell edges)
  light       d_gradient_01 per exposed side, facing inward (bright at the edge)
  fill        lightsquare_01_05_color near-black
  corner block (joint) at convex corners: square_g_05 + d_gradient_c_01 + invis_square_01 .8 / _small .8 / .6, rings cut around it."""
import sys; sys.path.insert(0,'../../tools'); import gdrender as g
from shapely.geometry import box, LineString
from shapely.ops import unary_union
HOT=(236,150,255); COL=(205,50,255); MID=(140,30,200); DIM=(80,15,125); FILL=(14,2,22)
DIRS={'N':(0,1),'E':(1,0),'S':(0,-1),'W':(-1,0)}; ROT={'N':0,'E':90,'S':180,'W':270}
LEFT={'N':'W','E':'N','S':'E','W':'S'}; RIGHT={v:k for k,v in LEFT.items()}
def build(cells,O=None):
    O=[] if O is None else O; C=set(cells)
    def ob(**k): assert k['x']%7.5==0 and k['y']%7.5==0,('off grid',k); O.append(k)
    has=lambda i,j: (i,j) in C
    corners=[]
    for (i,j) in C:
        cx,cy=i*30+15,j*30+15
        ob(s='lightsquare_01_05_color',x=cx,y=cy,base=FILL,z=1)
        exp={d for d,(di,dj) in DIRS.items() if not has(i+di,j+dj)}
        for d in exp:
            li,lj=DIRS[LEFT[d]]; ri,rj=DIRS[RIGHT[d]]
            endL=not has(i+li,j+lj); endR=not has(i+ri,j+rj)          # the edge stops here (convex corner) -> mitre
            s,fx=('blockOutlineThick_03',0) if endL and endR else (('blockOutlineThick_02',0) if endL else (('blockOutlineThick_02',1) if endR else ('blockOutlineThick_08',0)))
            ob(s=s,x=cx,y=cy,rot=ROT[d],fx=fx,base=HOT,glow=COL,z=6)
        if len(exp)>=2 and any(LEFT[a]==b for a in exp for b in exp): corners.append((i,j))
    xs=[i for i,_ in C]; ys=[j for _,j in C]; big=min(max(xs)-min(xs),max(ys)-min(ys))>=2
    if not big: corners=[]                                              # small blocks: no joints, one tight ring
    shape=unary_union([box(i*30,j*30,i*30+30,j*30+30) for i,j in C])
    holes=unary_union([box(i*30,j*30,i*30+30,j*30+30) for i,j in corners]) if corners else None
    for inset,col,op in (((30,COL,.9),(45,DIM,.8)) if big else ((15,COL,.9),)):
        r=shape.buffer(-inset,join_style=2)
        if r.is_empty: continue
        rings=[p.exterior for p in getattr(r,'geoms',[r])]
        for ring in rings:
            cs=list(ring.coords)
            for (x0,y0),(x1,y1) in zip(cs,cs[1:]):
                n=int(round(max(abs(x1-x0),abs(y1-y0))/30))
                for k in range(n):
                    mx=x0+(x1-x0)*(k+.5)/n; my=y0+(y1-y0)*(k+.5)/n
                    seg=LineString([(x0+(x1-x0)*k/n,y0+(y1-y0)*k/n),(x0+(x1-x0)*(k+1)/n,y0+(y1-y0)*(k+1)/n)])
                    if holes is not None and seg.intersection(holes).length>1: continue   # never overlap the corner block
                    ob(s='blockOutline_02',x=mx,y=my,rot=90 if x0==x1 else 0,base=col,op=op,glow=col if op>.85 else None,z=4)
    for i,j in corners:
        cx,cy=i*30+15,j*30+15
        ob(s='square_g_05',x=cx,y=cy,base=(40,5,62),z=3); ob(s='d_gradient_c_01',x=cx,y=cy,rot=180,base=(110,18,150),op=.5,z=3.1)
        for n,sc in (('invis_square_01',.8),('invis_square_01_small',.8),('invis_square_01',.6)): ob(s=n,x=cx,y=cy,sc=sc,base=COL,z=3.2)
    return O
def rect(i,j,w,h): return [(a,b) for a in range(i,i+w) for b in range(j,j+h)]
if __name__=='__main__':
    import cv2,numpy as np
    # my own structure: a 4x5 hall, a 2x3 tower stepped onto its right shoulder, a 3x1 ledge out left, a 2x2 keep on top
    O=[]
    for m in (rect(0,0,4,5),rect(4,0,3,3),rect(1,5,2,2),rect(4,3,2,2)): build(m,O)   # separate blocks, touching, never overlapping; O.append(dict(s='d_gradient_06',x=105,y=21*5.5/2-5.5,sx=16,sy=5.5,base=(0,0,0),z=100))
    im=g.render(O,240,240,((0,0,0),(0,0,0))); cv2.imwrite('blockset.png',im)
    ref=cv2.imread('C:/Users/liu98/Downloads/download (3).jpg'); ref=cv2.resize(ref,(int(ref.shape[1]*im.shape[0]/ref.shape[0]),im.shape[0]))
    cv2.imwrite('cmp.png',np.hstack([ref,np.zeros((im.shape[0],8,3),np.uint8),im]))
    print(len(O),'objects',sorted({o['s'] for o in O}))
