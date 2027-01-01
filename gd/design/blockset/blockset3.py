"""Block set v3: every edge RUN is one object per line (no per-cell tiles -> no seams), 3 lines hugging the edge (0/6/12),
one light gradient per run, frames open at the bottom, shared sides drawn once (earlier block owns), gate = own block with a
glowing centre column, nested triangle caps with glowing fill, top-layer fade to black. Whole-unit positions (asserted)."""
import sys; sys.path.insert(0,'../../tools'); import gdrender as g
EDGE=(255,225,255); L1=(220,130,255); L2=(165,75,245); FILL=(10,2,20); GL=(150,40,255)
N,E,S,W=(0,1),(1,0),(0,-1),(-1,0)
def build(blocks,caps,columns=(),centres=()):
    O=[]; owner={}
    for bi,cells in enumerate(blocks):
        for c in cells: owner.setdefault(c,bi)
    def ob(**k): assert float(k['x']).is_integer() and float(k['y']).is_integer(),('not whole',k); O.append(k)
    for bi,cells in enumerate(blocks):
        C=set(cells)
        bx0=min(c[0] for c in C); bx1=max(c[0] for c in C); by1=max(c[1] for c in C)
        def dr(i,j,d,inner=False):
            n=(i+d[0],j+d[1])
            if n in C or d==S: return False
            cut=n in owner and bx0<=n[0]<=bx1 and n[1]<=by1      # neighbour is a block carved out of this one (gate)
            if inner and not cut: return True
            return n not in owner or d==N or owner[n]>bi
        for (i,j) in C: ob(s='lightsquare_01_05_color',x=i*30+15,y=j*30+15,base=FILL,z=1)
        for d in (N,E,W):
            key=(lambda c:(c[1],c[0])) if d==N else (lambda c:(c[0],c[1]))
            groups=[]
            for c in sorted((c for c in C if dr(c[0],c[1],d,True)),key=key):
                if groups and key(c)[0]==key(groups[-1][-1])[0] and key(c)[1]==key(groups[-1][-1])[1]+1: groups[-1].append(c)
                else: groups.append([c])
            for grp in groups:
                (i0,j0),(i1,j1)=grp[0],grp[-1]; n=len(grp)
                outer=all(dr(c[0],c[1],d) for c in grp)
                for k,col in ((0,EDGE),(6,L1),(12,L2)):
                    if k==0 and not outer: continue
                    if d==N:
                        a=i0*30+(k if dr(i0,j0,W,True) else 0); b=i1*30+30-(k if dr(i1,j1,E,True) else 0); y=j0*30+29-k
                        ob(s='blockOutline_02',x=(a+b)/2,y=y,sx=(b-a)/30,base=col,glow=GL if k==0 else None,z=5-k/100)
                    else:
                        x=i0*30+1+k if d==W else i0*30+29-k; top=j1*30+30-(k if dr(i1,j1,N,True) else 0); bot=j0*30
                        ob(s='blockOutline_02',x=x,y=(top+bot)/2,rot=90,sx=(top-bot)/30,base=col,glow=GL if k==0 else None,z=5-k/100)
                if d==N:
                    for end,(ci,cj),sgn in ((W,grp[0],1),(E,grp[-1],-1)):
                        if dr(ci,cj,end,True):
                            cx=ci*30+(0 if sgn==1 else 30); cy=cj*30+30
                            ob(s='blockOutline_02',x=cx+sgn*6,y=cy-6,rot=45*sgn,sx=12*1.4142/30,base=L2,z=4.9)
                if d==N: ob(s='d_gradient_01',x=i0*30+15*n,y=j0*30+30-25,rot=180,sx=30*n/31,sy=50/21,base=GL,add=1,op=.65,z=2)
                else: ob(s='d_gradient_01',x=i0*30+(25 if d==W else 5),y=j0*30+15*n,rot=90 if d==W else -90,sx=30*n/31,sy=50/21,base=GL,add=1,op=.45,z=2)
    for x,y0,y1 in columns:                                      # glowing centre column of a gate
        for w,op,col in ((2.6,.35,GL),(1.3,.55,GL),(.5,.9,L1)): ob(s='lightsquare_01_05_color',x=x,y=(y0+y1)//2,sx=w*12/30,sy=(y1-y0)/30,base=col,add=1,op=op,z=3)
    for x,y,sc in centres: ob(s='lightsquare_03_05_color',x=x,y=y,sc=sc,base=L2,z=3); ob(s='lightsquare_02_01',x=x,y=y,sc=sc,base=L1,z=3.1)
    for cx,base,sz in caps:
        ob(s='d_ball_08',x=cx,y=base+round(15*sz),sc=round(sz*30)/30,base=GL,add=1,op=.45,z=5.9)
        for f,col in ((1,EDGE),(.66,L1),(.4,L2)): ob(s='colorSpike_01',x=cx,y=base+round(15*sz*f),sc=round(sz*f*30)/30,base=col,glow=GL if f==1 else None,z=6)
        ob(s='d_ball_08',x=cx,y=base+round(15*sz*.22),sc=round(sz*.22*30)/30,base=(255,120,230),z=6.1)
    return O
def rect(i,j,w,h): return [(a,b) for a in range(i,i+w) for b in range(j,j+h)]
if __name__=='__main__':
    import cv2,numpy as np
    gate=rect(3,0,2,3); hall=[c for c in rect(2,0,4,5) if c not in gate]
    blocks=[gate,hall,rect(0,0,2,4),rect(3,5,2,2)]
    caps=[(30,120,1.0),(120,210,1.1),(75,150,.6),(165,150,.6)]
    O=build(blocks,caps,columns=[(120,0,78)],centres=[(120,180,.8)])
    for h in (90,45): O.append(dict(s='d_gradient_06',x=90,y=round(21*h/13/2-h/13),sx=13,sy=h/13,base=(0,0,0),z=100))
    O.append(dict(s='lightsquare_01_05_color',x=90,y=4,sx=7,sy=.3,base=(0,0,0),z=101))
    im=g.render(O,190,240,((0,0,0),(0,0,0))); cv2.imwrite('bs3.png',im)
    ref=cv2.imread('C:/Users/liu98/Downloads/download (3).jpg'); ref=cv2.resize(ref,(int(ref.shape[1]*im.shape[0]/ref.shape[0]),im.shape[0]))
    cv2.imwrite('cmp3.png',np.hstack([ref,np.zeros((im.shape[0],8,3),np.uint8),im])); print(len(O),'objects',sorted({o['s'] for o in O}))
