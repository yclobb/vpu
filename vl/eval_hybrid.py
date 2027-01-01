"""Hybrid: an outside look (simulated by the marks = a PERFECT looker) says where the target is every N s; plain
OpenCV VitTrack carries it between looks. No rules of ours. Control 'hold' = keep the last look, no tracking.
Each mark is scored BEFORE that moment's look is applied. err = centre distance / target size (sqrt area)."""
import numpy as np, time
import fuse as FU
from eval_general import clips
from eval_trackers import Lazy
def mid(b): return ((b[0]+b[2])/2, (b[1]+b[3])/2)
tot = {}
for name, path, m in clips():
    t0 = m[0][0]; t1 = m[-1][0] + .1; fr = Lazy(path, t0, t1, 30.0); n = int((t1-t0)*30); F = [fr[i].copy() for i in range(min(n, len(fr)))]; n = len(F)
    gaps = np.diff([t for t, _ in m]); print(f'\n{name}: {t1-t0:.1f} s, {len(m)} marks, median gap {np.median(gaps):.1f} s max {gaps.max():.1f}')
    for N in (None, 4, 2, 1, .5):
        at = {}
        for t, b in m[1:]: at[min(n-1, round((t-t0)*30))] = (t, b)
        b = m[0][1]; v = FU._vit(F[0], *mid(b), (b[2]-b[0], b[3]-b[1])); pos = hold = mid(b); last = t0; looks = 1; R = []; ms = 0
        for i in range(1, n):
            s = time.perf_counter(); ok, q = v.update(F[i]); ms += time.perf_counter()-s
            if ok and q[2] > 0: pos = (q[0]+q[2]/2, q[1]+q[3]/2)
            if i in at:
                t, b = at[i]; c = mid(b); sz = ((b[2]-b[0])*(b[3]-b[1]))**.5
                R.append([b[0]<=p[0]<=b[2] and b[1]<=p[1]<=b[3] for p in (hold, pos)] + [np.hypot(p[0]-c[0], p[1]-c[1])/sz for p in (hold, pos)])
                if N and t-last >= N-1e-6: v = FU._vit(F[i], *c, (b[2]-b[0], b[3]-b[1])); pos = hold = c; last = t; looks += 1
        R = np.array(R, float)
        print(f'  look every {N or "never"}: looks {looks:2d} | hold {int(R[:,0].sum())}/{len(R)} err {np.median(R[:,2]):.2f} | VitTrack {int(R[:,1].sum())}/{len(R)} err {np.median(R[:,3]):.2f} | {ms/n*1000:.1f} ms/frame', flush=True)
