"""Camera moves for a VPU pack: zoom (with the box it zooms into), pan, tilt, roll.
Per step (12/s, 320x180, DIS medium): one zoom+shift+turn fit; points that don't move in proportion are ignored.
Moves = runs of steps where the camera is moving, split at cuts; each run is judged by its totals."""
import numpy as np, cv2
W,H=320,180; PER_S=12
gy,gx=np.mgrid[0:H:12,0:W:12].astype(np.float32); P=np.stack([gx.ravel(),gy.ravel()],1)
def read(path):
    cap=cv2.VideoCapture(path); fps=cap.get(5); st=max(1,round(fps/PER_S)); i=0; T=[];F=[]
    while True:
        ok,f=cap.read()
        if not ok: break
        if i%st==0: T.append(i/fps); F.append(cv2.cvtColor(cv2.resize(f,(W,H),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY))
        i+=1
    return np.array(T),F
def steps(F):
    fl=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); out=[]
    for a,b in zip(F,F[1:]):
        d=fl.calc(a,b,None)[gy.astype(int),gx.astype(int)].reshape(-1,2); Q=P+d
        k=(Q[:,0]>1)&(Q[:,0]<W-2)&(Q[:,1]>1)&(Q[:,1]<H-2)
        A,inl=cv2.estimateAffinePartial2D(P[k],Q[k],ransacReprojThreshold=max(1.,.15*np.median(np.hypot(*d[k].T))))
        if A is None: A=np.float32([[1,0,0],[0,1,0]]); cut=True; expl=0.; e_raw=e_w=0.; cover=0
        else:   # does the camera move EXPLAIN the change? undo it on a and see how much closer a gets to b.
                # animation, cuts and noise give flow too, but undoing a 'camera move' doesn't make the pictures match.
            af,bf=a.astype(np.float32),b.astype(np.float32); wa=cv2.warpAffine(af,A,(W,H),borderValue=-1); m=wa>=0
            e_raw=np.mean(np.abs(af-bf)[m]); e_w=np.mean(np.abs(wa-bf)[m])
            expl=1-e_w/max(e_raw,1e-3)
            # a camera move moves the WHOLE scene: count textured points that follow the fit, per quarter of the picture
            eig=cv2.cornerMinEigenVal(af,5); tex=eig[P[k][:,1].astype(int),P[k][:,0].astype(int)]>2e-4*255*255
            good=inl.ravel().astype(bool)&tex; pk=P[k][good]
            cover=sum(int(np.sum(((pk[:,0]<W/2)==qx)&((pk[:,1]<H/2)==qy))>3) for qx in (0,1) for qy in (0,1))
            cut = e_raw>8 and expl<.25        # a big change the camera move doesn't explain: cut/animation, the run breaks
            sc=np.hypot(A[0,0],A[1,0]); jump=abs(np.log(sc))>np.log(1.25) or np.hypot(*(A[:,2]/[W,H]))>.25
            cut = cut or jump                 # a camera has momentum: x1.25 or a quarter screen in 1/12 s is a jump in the picture, not a move
        s=np.hypot(A[0,0],A[1,0]); c=np.array([W/2,H/2]); sh=A[:,:2]@c+A[:,2]-c
        out.append(dict(A=A,cut=cut,expl=expl,e_raw=e_raw,e_w=e_w,cover=cover,z=np.log(s),roll=np.degrees(np.arctan2(A[1,0],A[0,0])),sx=sh[0]/W,sy=sh[1]/H))
    return out
def whole_move_explained(F,S,a,b):
    """one test over the whole move: undo the combined move on its first picture, compare with its last"""
    M=np.eye(3)
    for s in S[a:b+1]: M=np.vstack([s['A'],[0,0,1]])@M
    f0,f1=F[a].astype(np.float32),F[b+1].astype(np.float32)
    w=cv2.warpAffine(f0,M[:2].astype(np.float32),(W,H),borderValue=-1); m=w>=0
    if m.mean()<.2: return 0.
    return 1-np.mean(np.abs(w-f1)[m])/max(np.mean(np.abs(f0-f1)[m]),1e-3)
def moves(T,S,still_z=.004,still_sl=.006,gap=3,F=None):
    """runs of moving steps (a few still steps allowed inside), split at cuts"""
    mov=np.array([not s['cut'] and (abs(s['z'])>still_z or max(abs(s['sx']),abs(s['sy']))>still_sl) for s in S])
    runs=[];a=None;quiet=0
    for i,m in enumerate(mov):
        if S[i]['cut']:
            if a is not None: runs.append((a,i-1-quiet)); a=None
            continue
        if m:
            if a is None: a=i
            elif abs(S[i]['z'])>still_z and np.sign(S[i]['z'])!=np.sign(sum(s['z'] for s in S[max(a,i-6):i])) and \
                 abs(sum(s['z'] for s in S[max(a,i-6):i]))>3*still_z:      # zoom turned the other way: new move
                runs.append((a,i-1)); a=i
            quiet=0
        elif a is not None:
            quiet+=1
            if quiet>gap: runs.append((a,i-quiet)); a=None; quiet=0
    if a is not None: runs.append((a,len(S)-1-quiet))
    out=[]
    for a,b in runs:
        r=S[a:b+1]
        ex=sum(s['e_raw']-s['e_w'] for s in r)/max(sum(s['e_raw'] for s in r),1e-3)   # share of ALL the move's change the camera explains
        if ex<.25: continue
        z=np.exp(sum(s['z'] for s in r)); sx=sum(abs(s['sx']) for s in r); sy=sum(abs(s['sy']) for s in r)
        roll=sum(s['roll'] for s in r); lz=abs(np.log(z)); sl=max(sx,sy)
        M=np.eye(3)
        for s in r: M=np.vstack([s['A'],[0,0,1]])@M
        whole=np.median([s['cover'] for s in r])>=3        # moving evidence across the frame, not one object
        if lz>np.log(1.15) and sl/lz<2: kind=('zoom in' if z>1 else 'zoom out') if whole else ('object grows' if z>1 else 'object shrinks')
        elif abs(roll)>10 and abs(roll)/90>sl: kind='roll'
        elif sl>.3: kind='pan' if sx>=sy else 'tilt'
        else: continue
        e=dict(kind=kind,t0=T[a],t1=T[b+1],zoom=z,roll=roll,slide=(sx,sy),ex=ex,n=b-a+1,M=M)
        if kind.startswith('zoom'):
            Mi=np.linalg.inv(M) if z>1 else M          # zoom in: end view inside start; zoom out: start view inside end
            cr=(Mi@np.c_[[[0,0],[W,0],[W,H],[0,H]],np.ones(4)].T).T[:,:2]
            lo=np.clip(cr.min(0),0,[W,H]); hi=np.clip(cr.max(0),0,[W,H])
            e['box']=(lo[0]/W,lo[1]/H,hi[0]/W,hi[1]/H)    # on the picture at t0 (zoom in) or t1 (zoom out)
        out.append(e)
    return merge(out)
def box_of(M,zoom_in):
    Mi=np.linalg.inv(M) if zoom_in else M
    cr=(Mi@np.c_[[[0,0],[W,0],[W,H],[0,H]],np.ones(4)].T).T[:,:2]
    lo=np.clip(cr.min(0),0,[W,H]); hi=np.clip(cr.max(0),0,[W,H]); return (lo[0]/W,lo[1]/H,hi[0]/W,hi[1]/H)
def merge(ev,gap=1.0,tol=.01):
    """rolling counter: pieces of the same move close together become ONE line with the running total;
    a total within +-1% of the last reported one is 'no change' (not a new line)"""
    out=[]
    for e in ev:
        p=out[-1] if out else None
        if p and p['kind']==e['kind'] and e['t0']-p['t1']<=gap:
            p['M']=e['M']@p['M']; p['t1']=e['t1']; p['n']+=e['n']; p['roll']+=e['roll']
            p['slide']=(p['slide'][0]+e['slide'][0],p['slide'][1]+e['slide'][1])
            p['zoom']=float(np.sqrt(abs(np.linalg.det(p['M'][:2,:2]))))
            if p['kind'].startswith('zoom'): p['box']=box_of(p['M'],p['kind']=='zoom in')
        else: out.append(dict(e))
    return [e for e in out if not (e['kind'].startswith('zoom') and abs(e['zoom']-1)<=tol)]
def describe(e):
    """one short line per move; numbers rounded so +-1% wobble never shows"""
    t=f"{e['t0']:.1f}-{e['t1']:.1f}s"
    if e['kind'].startswith('object'): return f"{t} {e['kind']} {max(e['zoom'],1/e['zoom']):.1f}x (graphic/object, camera still)"
    if e['kind'].startswith('zoom'):
        b=e['box']; cx,cy=(b[0]+b[2])/2,(b[1]+b[3])/2
        z=max(e['zoom'],1/e['zoom'])
        if (b[2]-b[0])*(b[3]-b[1]) < .5/(z*z):     # under half the area a pure zoom would show: most of the view left the old picture
            return f"{t} {e['kind']} {z:.1f}x while moving (view left the old picture)"
        where=("top-" if cy<.4 else "bottom-" if cy>.6 else "")+("left" if cx<.4 else "right" if cx>.6 else "centre")
        return f"{t} {e['kind']} {max(e['zoom'],1/e['zoom']):.1f}x {where} box {b[0]:.2f},{b[1]:.2f},{b[2]:.2f},{b[3]:.2f}"
    if e['kind']=='roll': return f"{t} roll {e['roll']:+.0f}deg"
    sx,sy=e['slide']; return f"{t} {e['kind']} {max(sx,sy):.1f} screens"

if __name__=="__main__":
    import sys
    for p in sys.argv[1:]:
        T,F=read(p); S=steps(F); print(p.split('/')[-1][:11], f"cuts {sum(s['cut'] for s in S)}")
        for e in moves(T,S,F=F): print("  ",describe(e))
