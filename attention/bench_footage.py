"""Train (tune) on three GD recordings, test on a held-out fourth level.
Event = top-10% cell change (threshold fixed from the TRAIN clips only). Prior = blurry region hint.
Episode = 20 consecutive frames (2 s); stats persist across frames inside an episode."""
import itertools
import time
from dataclasses import replace

import numpy as np

from footage import GX, GY
from vpu_attention.searcher import AttentionSearcher, Config, Item

TRAIN_KEYS, TEST_KEYS = ("1113", "1120", "1125"), ("1206",)
EP = 20
BUDGETS = (8, 16, 32)


def load(keys):
    cells, hints = [], []
    for k in keys:
        z = np.load(f"footage_{k}.npz")
        cells.append(z["cell"]); hints.append(z["hint"])
    return cells, hints


tr_c, tr_h = load(TRAIN_KEYS)
THR = np.percentile(np.concatenate([c.ravel() for c in tr_c]), 90)
HSCALE = np.percentile(np.concatenate([h.ravel() for h in tr_h]), 99)


def episodes(cells, hints):
    out = []
    for c, h in zip(cells, hints):
        for s in range(0, len(c) - EP + 1, EP):
            ev = c[s:s + EP] > THR
            pr = np.clip(np.repeat(np.repeat(h[s:s + EP], 3, 1), 3, 2) / HSCALE, 0, 1)
            out.append((ev, pr))
    return out


TRAIN = episodes(tr_c, tr_h)
TEST = episodes(*load(TEST_KEYS))
ITEMS = [Item((y, x), (float(x), float(y))) for y in range(GY) for x in range(GX)]
ORDER = [it.id for it in ITEMS]


def run_search(cfg, ep, B):
    ev, pr = ep
    s = AttentionSearcher(ITEMS, cfg)
    rec = []
    for f in range(len(ev)):
        s.begin_frame(pr[f].ravel(), B)
        found = 0
        for _ in range(B):
            a = s.next_look()
            if a is None:
                break
            r = 1.0 if ev[f][a] else 0.0
            found += r
            s.report(a, r)
        n = ev[f].sum()
        rec.append(found / n if n else 1.0)
    return float(np.mean(rec))


def run_greedy(ep, B):
    ev, pr = ep
    rng = np.random.default_rng(0)
    rec = []
    for f in range(len(ev)):
        pick = np.argsort(-(pr[f].ravel() + rng.random(pr[f].size) * 1e-6))[:B]
        n = ev[f].sum()
        rec.append(ev[f].ravel()[pick].sum() / n if n else 1.0)
    return float(np.mean(rec))


def run_random(ep, B):
    ev, _ = ep
    rng = np.random.default_rng(1)
    rec = []
    for f in range(len(ev)):
        pick = rng.choice(ev[f].size, B, replace=False)
        n = ev[f].sum()
        rec.append(ev[f].ravel()[pick].sum() / n if n else 1.0)
    return float(np.mean(rec))


def tune(cfg, grid):
    keys = list(grid)
    best, bc = -1, cfg
    for vals in itertools.product(*(grid[k] for k in keys)):
        c = replace(cfg, **dict(zip(keys, vals)))
        r = np.mean([run_search(c, e, 16) for e in TRAIN])
        if r > best:
            best, bc = r, c
    return bc, best


def main():
    t0 = time.time()
    print(f"train episodes {len(TRAIN)}, test episodes {len(TEST)}, event threshold {THR:.1f}, "
          f"events/frame train {np.mean([e[0].sum((1, 2)).mean() for e in TRAIN]):.1f} of {GX*GY}")
    g = {"C": [0.0, 0.01, 0.03, 0.1, 0.3], "ell": [0.5, 0.7, 1.0, 1.5, 2.0], "stat_decay": [0.0, 0.5, 0.8]}
    kr, r = tune(Config(), g)
    print(f"tuned KR-UCT: C={kr.C} ell={kr.ell} decay={kr.stat_decay} (train recall@16 {r:.3f}) {time.time()-t0:.0f}s", flush=True)
    ns, r = tune(Config(use_sharing=False), {"C": g["C"], "stat_decay": g["stat_decay"]})
    print(f"tuned sharing-off: C={ns.C} decay={ns.stat_decay} (train {r:.3f})", flush=True)
    uct, r = tune(Config(use_sharing=False, use_head_start=False), {"C": g["C"], "stat_decay": g["stat_decay"]})
    print(f"tuned plain UCT: C={uct.C} decay={uct.stat_decay} (train {r:.3f})", flush=True)
    rows = {"KR-UCT (sharing + head start)": lambda e, B: run_search(kr, e, B),
            "KR-UCT, sharing off": lambda e, B: run_search(ns, e, B),
            "Plain UCT": lambda e, B: run_search(uct, e, B),
            "Untuned KR-UCT (doc defaults)": lambda e, B: run_search(Config(), e, B),
            "Greedy (hint)": run_greedy, "Random": run_random}
    res = {n: {B: np.array([f(e, B) for e in TEST]) for B in BUDGETS} for n, f in rows.items()}
    print(f"\nHELD-OUT level (Riptide 120), recall per frame:")
    print(f"{'searcher':32s}" + "".join(f"{'B='+str(b):>10s}" for b in BUDGETS))
    for n, pb in res.items():
        print(f"{n:32s}" + "".join(f"{pb[B].mean():>10.3f}" for B in BUDGETS))
    ref = res["KR-UCT (sharing + head start)"]
    print("\nPaired vs KR-UCT on the same test episodes (points, mean +- SE):")
    for n, pb in res.items():
        if pb is ref:
            continue
        print(f"{n:32s}" + "".join(
            f"{100*(pb[B]-ref[B]).mean():+7.1f}+-{100*(pb[B]-ref[B]).std(ddof=1)/np.sqrt(len(TEST)):.1f}" for B in BUDGETS))
    print(f"({time.time()-t0:.0f}s)")


if __name__ == "__main__":
    main()
