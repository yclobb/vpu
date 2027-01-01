"""Failing carries: fresh look at mark k, plain VitTrack to mark k+1; strip of frames in between with box + score."""
import sys, numpy as np, cv2
import fuse as FU
from eval_general import clips
from eval_trackers import Lazy
S='C:/Users/liu98/AppData/Local/Temp/claude/s/465715705052/scratchpad/'
for name, path, m in clips():
    if name not in ('SuperTux','GTA6'): continue
    rows=[]
    for k in range(len(m)-1):
        (t0,b),(t1,e)=m[k],m[k+1]
        if t1-t0>4: continue
        fr=Lazy(path,t0,t1+.1,30.0); F=[fr[i].copy() for i in range(min(len(fr),round((t1-t0)*30)+1))]
        v=FU._vit(F[0],(b[0]+b[2])/2,(b[1]+b[3])/2,(b[2]-b[0],b[3]-b[1])); B=[tuple(map(float,(b[0],b[1],b[2]-b[0],b[3]-b[1])))]; sc=[1]; 
        for f in F[1:]:
            ok,q=v.update(f); B.append(q if ok else None); sc.append(v.getTrackingScore())
        q=B[-1]; hit=q is not None and e[0]<=q[0]+q[2]/2<=e[2] and e[1]<=q[1]+q[3]/2<=e[3]
        lost=next((i for i,x in enumerate(B) if x is None),None)
        print(name,k,f't={t0:.1f}-{t1:.1f} hit={hit} lost_at={lost} start {b} end {e} got {None if q is None else [round(x) for x in q]} score',[round(sc[i],2) for i in np.linspace(0,len(F)-1,6).astype(int)])
        if not hit and len(rows)<6:
            r=[]
            for i in np.linspace(0,len(F)-1,5).astype(int):
                im=F[i].copy()
                if B[i]: x,y,w,h=map(int,B[i]); cv2.rectangle(im,(x,y),(x+w,y+h),(0,0,255),2)
                else: cv2.putText(im,'LOST',(180,40),0,1,(0,0,255),2)
                if i==len(F)-1: cv2.rectangle(im,(e[0],e[1]),(e[2],e[3]),(0,255,0),2)
                cv2.putText(im,f'{t0+i/30:.2f}s {sc[i]:.2f}',(5,290),0,.7,(0,255,255),2); r.append(im)
            rows.append(np.hstack(r))
    cv2.imwrite(S+f'hy_{name}.jpg',cv2.resize(np.vstack(rows),None,fx=.8,fy=.8))
