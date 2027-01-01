"""Block set v2, fixes the 5 differences Lucas's eye caught: towers + triangle caps (silhouette), 3 thin lines HUGGING the edge
(insets 0/6/12), frames OPEN at the bottom, light fades inward (line colour ramp) and down to black (top-layer fade), no glow on
inner tiles (no join dots), shared side edges drawn once (no double borders), violet + white-hot edge. Whole-unit positions."""
import sys; sys.path.insert(0,'../../tools'); import gdrender as g
EDGE=(255,225,255); L1=(190,80,255); L2=(120,40,220); L3=(70,20,150); FILL=(10,2,20); GL=(150,40,255)
N,E,S,W=(0,1),(1,0),(0,-1),(-1,0)
def build(blocks,caps):
    O=[]; owner={}
    for bi,cells in enumerate(blocks):
        for c in cells: owner[c]=bi
    def ob(**k): assert float(k['x']).is_integer() and float(k['y']).is_integer(),('not whole',k); O.append(k)
    def line(x0,y0,x1,y1,col,glow):
        L=abs(x1-x0)+abs(y1-y0); ob(s='blockOutline_02',x=(x0+x1)/2,y=(y0+y1)/2,rot=0 if y0==y1 else 90,sx=L/30,base=col,glow=GL if glow else None,z=5 if glow else 4)
    for bi,cells in enumerate(blocks):
        C=set(cells)
        def draws(i,j,d):
            n=(i+d[0],j+d[1])
            if n in C or d==S: return False                     # interior, or bottom = open
            if n not in owner: return True
            return d==N or owner[n]>bi                           # tops always; a shared side belongs to the earlier block
        for (i,j) in C:
            x0,y0=i*30,j*30; ob(s='lightsquare_01_05_color',x=x0+15,y=y0+15,base=FILL,z=1)
            for d in (N,E,W):
                if not draws(i,j,d): continue
                for k,col in ((0,EDGE),(6,L1),(12,L2)):
                    if d==N:
                        a=x0+(k if draws(i,j,W) else 0); b=x0+30-(k if draws(i,j,E) else 0); y=y0+30-1-k; line(a,y,b,y,col,k==0)
                    else:
                        x=x0+1+k if d==W else x0+30-1-k; top=y0+30-(k if draws(i,j,N) else 0); line(x,y0,x,top,col,k==0)
    for bi,cells in enumerate(blocks):
        C=set(cells)
        def dr(i,j,d):
            n=(i+d[0],j+d[1])
            if n in C or d==S: return False
            return n not in owner or d==N or owner[n]>bi
        for d in (N,E,W):
            run=sorted(c for c in C if dr(c[0],c[1],d)); key=(lambda c:(c[1],c[0])) if d==N else (lambda c:(c[0],c[1]))
            run.sort(key=key); groups=[]
            for c in run:
                if groups and key(c)[0]==key(groups[-1][-1])[0] and key(c)[1]==key(groups[-1][-1])[1]+1: groups[-1].append(c)
                else: groups.append([c])
            for grp in groups:
                i0,j0=grp[0]; n=len(grp)
                if d==N: ob(s='d_gradient_01',x=i0*30+15*n,y=j0*30+30-10,rot=180,sx=30*n/31,sy=20/21,base=GL,add=1,op=.75,z=2)
                else:
                    x=i0*30+10 if d==W else i0*30+20; ob(s='d_gradient_01',x=x,y=j0*30+15*n,rot=90 if d==W else -90,sx=30*n/31,sy=20/21,base=GL,add=1,op=.6,z=2)
    for cx,base,sz in caps:                                      # nested triangles sharing one base line + small filled core
        for f,col in ((1,EDGE),(.66,L1),(.4,L2)):
            ob(s='colorSpike_01',x=cx,y=base+round(15*sz*f),sc=round(sz*f*30)/30,base=col,glow=GL if f==1 else None,z=6)
        ob(s='d_ball_08',x=cx,y=base+round(15*sz),sc=round(sz*30)/30,base=GL,add=1,op=.45,z=5.9)
        ob(s='d_ball_08',x=cx,y=base+round(15*sz*.22),sc=round(sz*.22*30)/30,base=(255,120,230),z=6.1)
    return O
def rect(i,j,w,h): return [(a,b) for a in range(i,i+w) for b in range(j,j+h)]
if __name__=='__main__':
    import cv2,numpy as np
    # my own: tall left spire, a wide hall, a gate block standing in front-right of the hall's base (beside it, not over it), keep on the hall
    gate=rect(3,0,2,3); hall=[c for c in rect(2,0,4,5) if c not in gate]
    blocks=[rect(0,0,2,4),hall,gate,rect(3,5,2,2)]
    caps=[(30,120,1.0),(120,210,1.1),(75,150,.6),(165,150,.6)]
    O=build(blocks,caps)
    for h,top in ((90,1.0),(45,1.0)):                                   # fade the whole base to black (top layer)
        O.append(dict(s='d_gradient_06',x=90,y=round(21*h/13/2-h/13),sx=13,sy=h/13,base=(0,0,0),z=100))
    O.append(dict(s='lightsquare_01_05_color',x=120,y=4,sx=9,sy=.3,base=(0,0,0),z=101))
    im=g.render(O,240,240,((0,0,0),(0,0,0))); cv2.imwrite('bs2.png',im)
    ref=cv2.imread('C:/Users/liu98/Downloads/download (3).jpg'); ref=cv2.resize(ref,(int(ref.shape[1]*im.shape[0]/ref.shape[0]),im.shape[0]))
    cv2.imwrite('cmp2.png',np.hstack([ref,np.zeros((im.shape[0],8,3),np.uint8),im])); print(len(O),'objects')
