"""Round 5: spend looks where the surprise is (doc: "surprises, not frames").
Same total budget per 2-s episode (16 x 20 looks); frame f gets B_f proportional to (periphery change)^alpha,
at least 2. alpha = 0 is the current fixed budget. Metric: event-weighted recall (events found / events present
over the episode), since per-frame averaging would ignore that busy frames hold more events.
Searcher constants = round-1 champion (C 0.1, ell 0.7, decay 0.5), per-cell prior."""
import time

import numpy as np

import auto_train as A
from vpu_attention.searcher import AttentionSearcher, Config

CFG = Config(C=0.1, ell=0.7, stat_decay=0.5)
B_MEAN, B_MIN = 16, 2


def budgets(pr, alpha):
    w = np.maximum(pr.reshape(len(pr), -1).sum(1), 1e-6) ** alpha
    total = B_MEAN * len(pr)
    b = B_MIN + (total - B_MIN * len(pr)) * w / w.sum()
    b = np.floor(b).astype(int)
    b[np.argsort(-(w))[: total - b.sum()]] += 1          # hand out the rounding remainder
    return b


def run_alloc(ep, alpha, greedy=False):
    ev, pr = ep
    s = AttentionSearcher(A.ITEMS, CFG)
    found = present = 0
    for f, B in enumerate(budgets(pr, alpha)):
        n = ev[f].sum()
        cam = n > A.CAMERA_FRAC * ev[f].size
        if greedy:
            pick = np.argsort(-pr[f].ravel(), kind="stable")[:B]
            got = ev[f].ravel()[pick].sum()
        else:
            s.begin_frame(pr[f].ravel(), B)
            got = 0
            for _ in range(B):
                a = s.next_look()
                if a is None:
                    break
                r = 1.0 if ev[f][a] else 0.0
                got += r
                s.report(a, r)
        if not cam:
            found += got
            present += n
    return found / present if present else float("nan")


def eps_for(keys, fit):
    v = A.Variant("cell", "cell", CFG, {})
    return [e for k in keys for e in A.episodes(k, v.priors(fit, k))]


def main():
    t0 = time.time()
    alphas = [0.0, 0.5, 1.0, 1.5, 2.0]
    A.log(f"\n## Round 5 {time.strftime('%Y-%m-%d %H:%M')}: surprise-weighted look budget (alpha), event-weighted recall")
    cv = {a: [] for a in alphas}
    for lvl, held in A.LEVELS.items():
        fit = [k for k in A.KEYS_TRAIN if k not in held]
        for a in alphas:
            cv[a] += [run_alloc(e, a) for e in eps_for(held, fit)]
    base = np.array(cv[0.0])
    line = []
    for a in alphas:
        d = 100 * (np.array(cv[a]) - base)
        m = ~np.isnan(d)
        line.append(f"alpha {a}: {np.nanmean(cv[a]):.3f} ({d[m].mean():+.1f}+-{d[m].std(ddof=1)/np.sqrt(m.sum()):.1f})")
    A.log("  CV (held-out level, both ways): " + "; ".join(line))
    best = max(alphas, key=lambda a: np.nanmean(cv[a]))
    d = 100 * (np.array(cv[best]) - base)
    m = ~np.isnan(d)
    keep = best != 0.0 and d[m].mean() > 2 * d[m].std(ddof=1) / np.sqrt(m.sum())
    A.log(f"R5 best alpha {best}: {'KEEP' if keep else 'reject'}  ({time.time()-t0:.0f}s)")
    test = eps_for([A.KEY_TEST], list(A.KEYS_TRAIN))
    for a in sorted({0.0, best}):
        r = np.array([run_alloc(e, a) for e in test])
        g = np.array([run_alloc(e, a, greedy=True) for e in test])
        A.log(f"  final test 07-24, alpha {a}: searcher {np.nanmean(r):.3f}, greedy {np.nanmean(g):.3f} (event-weighted, mean 16 looks/frame)")


if __name__ == "__main__":
    main()
