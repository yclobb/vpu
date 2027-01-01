"""Every mark = a fresh look; carry >=1 s to a later mark with each ready-made tracker. Also: does 'box size changed by
more than 2x since the look, or lost' flag the misses (so the tracker can ASK for a look)?"""
import numpy as np, cv2, time
import fuse as FU
from eval_general import clips
from eval_trackers import Lazy
mk={'Vit':None}
for n in ('CSRT','KCF','MIL'):
    c=getattr(cv2,f'Tracker{n}_create',None) or getattr(getattr(cv2,'legacy',None),f'Tracker{n}_create',None) or getattr(getattr(cv2,f'Tracker{n}',None),'create',None)
    if c: mk[n]=c
tab={}
for name,path,m in clips():
    pairs=[]
    for k in range(len(m)):
        j=next((j for j in range(k+1,len(m)) if m[j][0]-m[k][0]>=.95),None)
        if j and m[j][0]-m[k][0]<=4: pairs.append((m[k],m[j]))
    if len(pairs)>16: pairs=[pairs[i] for i in np.linspace(0,len(pairs)-1,16).astype(int)]
    R={k:[] for k in mk}; R['hold']=[]
    for (t0,b),(t1,e) in pairs:
        fr=Lazy(path,t0,t1+.1,30.0); F=[fr[i].copy() for i in range(min(len(fr),round((t1-t0)*30)+1))]
        box=(b[0],b[1],b[2]-b[0],b[3]-b[1]); a0=(box[2]*box[3])**.5; es=((e[2]-e[0])*(e[3]-e[1]))**.5
        def put(lab,p,alarm,ms): R[lab].append((e[0]<=p[0]<=e[2] and e[1]<=p[1]<=e[3], np.hypot(p[0]-(e[0]+e[2])/2,p[1]-(e[1]+e[3])/2)/es, alarm, ms))
        c0=(box[0]+box[2]/2,box[1]+box[3]/2); put('hold',c0,False,0)
        for lab,c in mk.items():
            if c is None: v=FU._vit(F[0],*c0,box[2:])
            else: v=c(); v.init(F[0],tuple(map(int,box)))
            p=c0; al=False; s=time.perf_counter()
            for f in F[1:]:
                ok,q=v.update(f)
                if ok and q[2]>0: p=(q[0]+q[2]/2,q[1]+q[3]/2); r=(q[2]*q[3])**.5/a0; al|=r>2 or r<.5
                else: al=True
            put(lab,p,al,(time.perf_counter()-s)/(len(F)-1)*1000)
    for lab,r in R.items():
        r=np.array(r,float); h=r[:,0]==1; a=r[:,2]==1
        print(f'{name:13s}{lab:5s} hit {h.sum():2d}/{len(r)} err {np.median(r[:,1]):.2f} | alarm on {int((a&~h).sum())}/{int((~h).sum())} misses, {int((a&h).sum())}/{int(h.sum())} hits | {r[:,3].mean():.1f} ms/frame',flush=True)
