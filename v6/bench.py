"""Share of the best possible reward found with B looks every half second.  Tuned on test23, judged on test22."""
import glob, itertools, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, f'{HERE}/../attention')
from vpu_attention.searcher import AttentionSearcher, Config, Item
from looks import GX, GY
ITEMS = [Item(i, (i % GX, i // GX)) for i in range(GX * GY)]

def run(h, r, B, how, cfg=None, scale=1., rng=None):
    got = 0.; ceiling = np.sort(r, 1)[:, -B:].sum()
    if how == 'hint':   return np.take_along_axis(r, np.argsort(-h, 1, kind='stable')[:, :B], 1).sum() / ceiling
    if how == 'random': return r.mean(1).sum() * B / ceiling
    if how == 'same place':             # no search: last step's best-known cells plus hint
        mem = np.zeros(r.shape[1])
        for t in range(len(r)):
            pick = np.argsort(-(h[t] * scale + mem), kind='stable')[:B]; got += r[t, pick].sum()
            mem *= .5; mem[pick] = r[t, pick]
        return got / ceiling
    s = AttentionSearcher(ITEMS, cfg)
    for t in range(len(r)):
        s.begin_frame(h[t] * scale, B)
        for _ in range(B):
            a = s.next_look(); got += r[t, a]; s.report(a, float(r[t, a]))
    return got / ceiling

if __name__ == '__main__':
    D = {os.path.basename(p)[:-4]: np.load(p) for p in sorted(glob.glob(f'{HERE}/tables/*.npz'))}
    D = {k: (v['hint'], v['reward']) for k, v in D.items()}
    tune = [k for k in D if k[:2] == '23']; test = [k for k in D if k[:2] == '22']
    score = lambda ks, *a, **k: np.array([run(*D[c], *a, **k) for c in ks])
    sc = (.1, .3, 1.)
    best_g = max(sc, key=lambda s: score(tune, 4, 'same place', scale=s).mean())
    grid = list(itertools.product((0., .003, .01, .03), (.4, .7, 1.), (.3, .5, .8), sc))
    res = [(score(tune, 4, 'kr', Config(C=c, ell=l, stat_decay=d), s).mean(), c, l, d, s) for c, l, d, s in grid]
    _, c, l, d, s = max(res); cfg = Config(C=c, ell=l, stat_decay=d); print('tuned', dict(C=c, ell=l, decay=d, scale=s), 'memory scale', best_g)
    off = Config(C=c, ell=l, stat_decay=d, use_sharing=False)
    for B in (2, 4, 8):
        rows = {'random': score(test, B, 'random'), 'hint only': score(test, B, 'hint'), 'hint+memory': score(test, B, 'same place', scale=best_g),
                'KR, sharing off': score(test, B, 'kr', off, s), 'KR-UCT': score(test, B, 'kr', cfg, s)}
        print(f'B={B} of {GX*GY}: ' + '  '.join(f'{k} {v.mean():.3f}' for k, v in rows.items()))
        for k in ('hint only', 'hint+memory', 'KR, sharing off'):
            d_ = rows['KR-UCT'] - rows[k]; print(f'    KR-UCT minus {k}: {100*d_.mean():+.1f} +- {100*d_.std(ddof=1)/len(d_)**.5:.1f} pts, better on {(d_>0).sum()}/{len(d_)} clips')
