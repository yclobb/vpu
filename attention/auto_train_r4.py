"""Round 4: carry the searcher's memory along with the camera scroll.
mix = 0: stats stay at their screen position (current behaviour; good for the player, who is screen-fixed)
mix = 1: stats move with the world (good for obstacles, orbs, portals)
mix is tuned inside each fold with the other constants. Same protocol as auto_train.py.
Usage: python auto_train_r4.py <prior kind: region|cell|learned>"""
import itertools
import sys
import time
from dataclasses import replace

import numpy as np

import auto_train as A
from vpu_attention.searcher import AttentionSearcher, Config

CELL_PX = 20.0


def episodes_sh(key, prior):
    ev = A.DATA[key]["cell"] > A.THR
    sh = A.DATA[key]["shift"] / CELL_PX
    return [(ev[s:s + A.EP], prior[s:s + A.EP], sh[s:s + A.EP]) for s in range(0, len(ev) - A.EP + 1, A.EP)]


def run_mix(cfg, mix, ep, B):
    ev, pr, sh = ep
    s = AttentionSearcher(A.ITEMS, cfg)
    rec = []
    for f in range(len(ev)):
        s.begin_frame(pr[f].ravel(), B)
        if mix > 0 and f > 0:
            N0, S0 = s.N.copy(), s.S.copy()
            s.shift_stats(float(sh[f][0]), float(sh[f][1]))
            s.N = mix * s.N + (1 - mix) * N0
            s.S = mix * s.S + (1 - mix) * S0
        found = 0
        for _ in range(B):
            a = s.next_look()
            if a is None:
                break
            r = 1.0 if ev[f][a] else 0.0
            found += r
            s.report(a, r)
        n = ev[f].sum()
        if n <= A.CAMERA_FRAC * ev[f].size:
            rec.append(found / n if n else 1.0)
    return float(np.mean(rec)) if rec else float("nan")


def tune(v, fit, grid):
    eps = [e for k in fit for e in episodes_sh(k, v.priors(fit, k))]
    best, bc = -1, None
    keys = list(grid)
    for vals in itertools.product(*(grid[k] for k in keys)):
        p = dict(zip(keys, vals))
        mix = p.pop("mix")
        c = replace(Config(), **p)
        r = np.nanmean([run_mix(c, mix, e, A.B_SEL) for e in eps])
        if r > best:
            best, bc = r, (c, mix)
    return bc


def cv(v, grid):
    out = []
    for lvl, held in A.LEVELS.items():
        fit = [k for k in A.KEYS_TRAIN if k not in held]
        c, mix = tune(v, fit, grid)
        A.log(f"    fold hold-out {lvl}: mix={mix} C={c.C} ell={c.ell} decay={c.stat_decay}")
        for hold in held:
            out += [run_mix(c, mix, e, A.B_SEL) for e in episodes_sh(hold, v.priors(fit, hold))]
    return np.array(out)


def main():
    kind = sys.argv[1] if len(sys.argv) > 1 else "region"
    t0 = time.time()
    v = A.Variant(f"R4 camera-carried memory ({kind} prior)", kind, Config(), A.GRID)
    g0 = dict(A.GRID, mix=[0.0])
    g1 = dict(A.GRID, mix=[0.0, 0.5, 1.0])
    A.log(f"\n## Round 4 {time.strftime('%Y-%m-%d %H:%M')}: champion prior = {kind}")
    a = cv(v, g0)
    b = cv(v, g1)
    m = ~np.isnan(a) & ~np.isnan(b)
    d = 100 * (b[m] - a[m])
    se = d.std(ddof=1) / np.sqrt(len(d))
    keep = d.mean() > 2 * se
    A.log(f"{v.name}: CV recall {b[m].mean():.3f} vs {a[m].mean():.3f}: {d.mean():+.1f} +- {se:.1f} pts -> "
          f"{'KEEP' if keep else 'reject'}  ({time.time()-t0:.0f}s)")
    if keep:
        c, mix = tune(v, list(A.KEYS_TRAIN), g1)
        eps = episodes_sh(A.KEY_TEST, v.priors(list(A.KEYS_TRAIN), A.KEY_TEST))
        cells, leads = [], []
        for B in A.BUDGETS:
            r = np.array([run_mix(c, mix, e, B) for e in eps])
            gr = np.array([A.greedy(e[:2], B) for e in eps])
            mm = ~np.isnan(r) & ~np.isnan(gr)
            cells.append(f"{r[mm].mean():.3f}")
            dd = 100 * (r[mm] - gr[mm])
            leads.append(f"{dd.mean():+.1f}+-{dd.std(ddof=1)/np.sqrt(mm.sum()):.1f}")
        A.log(f"  final test on the 07-24 level: recall {' / '.join(cells)} at B=8/16/32; lead over greedy {' / '.join(leads)} pts")
        A.log(f"  constants: mix={mix} C={c.C} ell={c.ell} decay={c.stat_decay}")


if __name__ == "__main__":
    main()
