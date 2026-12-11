"""One-parameter sweep vs the champion (R3 constants), leave-one-LEVEL-out on training levels only, B=16.
Usage: python sweep.py PARAM v1 v2 ...   (PARAM = any searcher Config field, e.g. plan_depth, sims_per_look)
Prints recall and the paired difference vs champion with SE. Never touches the 07-24 test level."""
import sys, numpy as np, auto_train as A
from dataclasses import replace
from vpu_attention.searcher import Config
CHAMP = Config(C=0.02, ell=0.85, stat_decay=0.3, N0=2.0)
param, vals = sys.argv[1], sys.argv[2:]
B = 16
v = A.Variant("c", "cell", CHAMP, {}); eps = []
for lvl, held in A.LEVELS.items():
    fit = [k for k in A.KEYS_TRAIN if k not in held]
    eps += [e for k in held for e in A.episodes(k, v.priors(fit, k))]
base = np.array([A.run(CHAMP, e, B) for e in eps])
print(f"champion: {np.nanmean(base):.4f}  (n={len(eps)} episodes)", flush=True)
for s in vals:
    val = type(getattr(CHAMP, param))(float(s)) if not isinstance(getattr(CHAMP, param), bool) else s == "1"
    cfg = replace(CHAMP, **{param: val})
    r = np.array([A.run(cfg, e, B) for e in eps]); d = 100 * (r - base); m = ~np.isnan(d)
    se = d[m].std(ddof=1) / np.sqrt(m.sum())
    print(f"{param}={val}: {np.nanmean(r):.4f}  {d[m].mean():+.2f} +- {se:.2f} pts  ({'BETTER' if d[m].mean() > 2*se else 'worse' if d[m].mean() < -2*se else 'tie'})", flush=True)
