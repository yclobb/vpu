"""Score the hybrid loop on my hand marks (made earlier, separately from the looks), next to 'hold' = last look, no tracking."""
import sys, json, numpy as np, lookloop as LL
from eval_general import clips
def score(tr, L, t0, marks, name):
    R = []
    for t, b in marks:
        seg = [(s, P) for s, P in tr[name] if s <= t + 1e-6]; looks = [s for s in L if s <= t and name in L[s]]
        if not seg or not looks: continue
        s, P = seg[-1]; p = P[min(len(P) - 1, round((t - s) * 30))]; l = L[max(looks)][name]; h = ((l[0] + l[2]) / 2, (l[1] + l[3]) / 2)
        c = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2); sz = ((b[2] - b[0]) * (b[3] - b[1])) ** .5
        R.append([b[0] <= q[0] <= b[2] and b[1] <= q[1] <= b[3] for q in (h, p)] + [np.hypot(q[0] - c[0], q[1] - c[1]) / sz for q in (h, p)])
    R = np.array(R, float); return f'hold {int(R[:,0].sum())}/{len(R)} err {np.median(R[:,2]):.2f} | loop {int(R[:,1].sum())}/{len(R)} err {np.median(R[:,3]):.2f}'
if __name__ == '__main__':
    M = {n: (p, m) for n, p, m in clips()}; S = sys.argv[1]
    for d, clip, obj, t0, t1 in (('ll_gta', 'GTA6', 'car', 0, 22.5), ('ll_st', 'SuperTux', 'penguin', .5, 34)):
        p, m = M[clip]; r = LL.run(p, t0, t1, f'{S}/{d}')
        print(f'== {clip}', r['cost'], score(r['tracks'], r['L'], t0, m, obj)); print('  ' + '\n  '.join(r['timeline'])); print('  ASK', r['ask'])
