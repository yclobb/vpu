"""One change, tested alone on the SAME looks: carry forward from look A and backward from look B, meet in the middle.
Controls: hold (last look), line (straight line between looks, no tracker). Prints each miss so the cause can be seen."""
import sys, numpy as np, lookloop as LL
from eval_general import clips
from eval_trackers import Lazy
M = {n: (p, m) for n, p, m in clips()}; S = sys.argv[1]; mid = lambda b: np.array([(b[0]+b[2])/2, (b[1]+b[3])/2])
def meet(F, a, b):
    n = len(F); A, ia = LL.carry(F, a, 'Vit'); B, ib = LL.carry(F[::-1], b, 'Vit'); B = B[::-1]
    ga = n if ia is None else ia; gb = -1 if ib is None else n - 1 - ib            # forward good before ga, backward good after gb
    out = []
    for i in range(n):
        w = i / max(n - 1, 1); fa, fb = i < ga, i > gb
        if fa and fb: p = (1-w)*np.array(A[i]) + w*np.array(B[i])
        elif fa: p = np.array(A[i])
        elif fb: p = np.array(B[i])
        else: i0, i1 = ga - 1, gb + 1; v = (i - i0) / (i1 - i0); p = (1-v)*np.array(A[i0]) + v*np.array(B[i1])
        out.append(p)
    return A, out, ga, gb
for d, clip, obj in (('ll_gta','GTA6','car'), ('ll_st','SuperTux','penguin')):
    p, m = M[clip]; L = LL.read_looks(f'{S}/{d}/looks.txt'); ts = [t for t in sorted(L) if obj in L[t]]; R = []
    for t0, t1 in zip(ts, ts[1:]):
        mk = [(t, b) for t, b in m if t0 <= t < t1]
        if not mk: continue
        fr = Lazy(p, t0, t1 + .1, 30.); F = [fr[i].copy() for i in range(round((t1-t0)*30)+1)]; n = len(F); a, b = L[t0][obj], L[t1][obj]
        A, T, ga, gb = meet(F, a, b)
        for t, e in mk:
            i = min(n-1, round((t-t0)*30)); w = i/(n-1); c = mid(e); sz = ((e[2]-e[0])*(e[3]-e[1]))**.5
            Q = [mid(a), (1-w)*mid(a)+w*mid(b), np.array(A[i]), np.array(T[i])]; h = [e[0]<=q[0]<=e[2] and e[1]<=q[1]<=e[3] for q in Q]; er = [float(np.hypot(*(q-c))/sz) for q in Q]
            R.append(h + er + [t - t0 > .2 and t1 - t > .2])
            if not all(h[2:]): print(f'   {clip} t={t:.1f} look {t0:.2f}->{t1:.2f} hits(hold,line,fwd,two-way)={[int(x) for x in h]} fwd good till {t0+ga/30:.2f} back good from {t0+gb/30:.2f} err {np.round(er,2).tolist()}')
    R = np.array(R, float)
    for lab, X in (('all marks', R), ('>0.2 s from any look', R[R[:,8]==1])):
        print(clip, lab, len(X), ' | '.join(f'{n} {int(X[:,k].sum())} err {np.median(X[:,4+k]):.2f}' for k, n in enumerate(('hold','line','forward','two-way'))), flush=True)
