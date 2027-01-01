"""Rank GD sprites (vpu/footage/gdtex) by silhouette match to a crop.  python silmatch.py FRAME.jpg X Y R [THRESH] [OUT.png]
X,Y,R in the frame's own pixels; THRESH = grey level splitting object from background (default 110; use 'dark' to take dark pixels)."""
import cv2,numpy as np,glob,os,sys
F,X,Y,R=sys.argv[1],*map(int,sys.argv[2:5]); TH=sys.argv[5] if len(sys.argv)>5 else '110'; OUT=sys.argv[6] if len(sys.argv)>6 else None
LIB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','footage','gdtex')
A=cv2.imread(F)[Y-R:Y+R,X-R:X+R]; g=cv2.cvtColor(A,cv2.COLOR_BGR2GRAY)
m=(g<60) if TH=='dark' else (g>int(TH)); q=cv2.resize(m.astype(np.float32),(40,40)); q-=q.mean(); q/=np.linalg.norm(q)+1e-6
res={}
for p in glob.glob(LIB+'/*/*.png'):
    a=cv2.imread(p,cv2.IMREAD_UNCHANGED)
    if a is None or a.ndim<3 or a.shape[2]<4 or min(a.shape[:2])<12: continue
    al=a[:,:,3]; ys,xs=np.where(al>40)
    if len(xs)<30: continue
    al=al[ys.min():ys.max()+1,xs.min():xs.max()+1]; s=max(al.shape); pad=np.zeros((s,s),np.uint8)
    pad[(s-al.shape[0])//2:(s-al.shape[0])//2+al.shape[0],(s-al.shape[1])//2:(s-al.shape[1])//2+al.shape[1]]=al
    for rot in (0,45,90):
        r=cv2.warpAffine(pad,cv2.getRotationMatrix2D((s/2,s/2),rot,1),(s,s)); t=cv2.resize((r>60).astype(np.float32),(40,40)); t-=t.mean(); n=np.linalg.norm(t)
        if n>1e-6:
            sc=float((q*t).sum()/n); k=os.path.relpath(p,LIB)
            if sc>res.get(k,(-9,0))[0]: res[k]=(sc,rot)
top=sorted(res.items(),key=lambda kv:-kv[1][0])[:12]
for k,(sc,rot) in top: print(f"{sc:.2f} {k} rot{rot}")
if OUT:
    H=80; tiles=[cv2.resize(A,(H,H)),cv2.cvtColor(cv2.resize(m.astype(np.uint8)*255,(H,H)),cv2.COLOR_GRAY2BGR)]
    for k,_ in top:
        a=cv2.imread(os.path.join(LIB,k),cv2.IMREAD_UNCHANGED); al=a[:,:,3:]/255.; rgb=(a[:,:,:3]*al+np.full_like(a[:,:,:3],70)*(1-al)).astype(np.uint8)
        h,w=rgb.shape[:2]; s=H/max(h,w); rr=cv2.resize(rgb,(max(1,int(w*s)),max(1,int(h*s)))); tiles.append(cv2.copyMakeBorder(rr,0,H-rr.shape[0],0,H-rr.shape[1],cv2.BORDER_CONSTANT))
    cv2.imwrite(OUT,np.hstack(tiles))
