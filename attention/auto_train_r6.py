"""Round 6: coarse-to-fine menu (doc: "at first only top-level pieces are on the menu; a piece's parts join the
menu if the look surprised the predictor").
Assumption the doc leaves open (stated, not hidden): a look at a REGION (3x3 cells) costs one look, does not count
as finding an event, and returns reward = fraction of its 9 cells that are events. If reward >= expand_reward,
its 9 cells join the menu. Cells are what recall counts. Compared with the flat menu (all 360 cells from the start)
at the same look budget, same level split and constants as the round-1 champion (C 0.1, ell 0.7, decay 0.5).
Prediction written before running: coarse-to-fine LOSES at B = 8-32, because region looks spend budget."""
import time
from dataclasses import replace

import numpy as np

import auto_train as A
from footage import GX, GY, RX, RY
from vpu_attention.searcher import AttentionSearcher, Config, Item

CFG = Config(C=0.1, ell=0.7, stat_decay=0.5)


def items_hier():
    its = []
    for ry in range(RY):
        for rx in range(RX):
            kids = [(y, x) for y in range(ry * 3, ry * 3 + 3) for x in range(rx * 3, rx * 3 + 3)]
            its.append(Item(("r", ry, rx), (rx * 3 + 1.0, ry * 3 + 1.0), None, 3.0, kids))
    for y in range(GY):
        for x in range(GX):
            its.append(Item((y, x), (float(x), float(y)), ("r", y // 3, x // 3), 1.0))
    return its


ITEMS_H = items_hier()


def run_hier(cfg, ep, B, region_hint):
    ev, pr = ep
    s = AttentionSearcher(ITEMS_H, cfg)
    rec = []
    for f in range(len(ev)):
        pri = {}
        for it in ITEMS_H:
            if it.id[0] == "r":
                pri[it.id] = float(region_hint[f][it.id[1], it.id[2]])
            else:
                pri[it.id] = float(pr[f][it.id])
        s.begin_frame(pri, B)
        s.on_menu[:] = False                          # each frame starts coarse: regions only
        for it in ITEMS_H:
            if it.parent is None:
                s.on_menu[s.idx[it.id]] = True
        found = 0
        for _ in range(B):
            a = s.next_look()
            if a is None:
                break
            if a[0] == "r":
                cells = ev[f][a[1] * 3:a[1] * 3 + 3, a[2] * 3:a[2] * 3 + 3]
                s.report(a, float(cells.mean()))
            else:
                r = 1.0 if ev[f][a] else 0.0
                found += r
                s.report(a, r)
        n = ev[f].sum()
        if n <= A.CAMERA_FRAC * ev[f].size:
            rec.append(found / n if n else 1.0)
    return float(np.mean(rec)) if rec else float("nan")


def region_hints(fit, key):
    v = A.Variant("r", "region", CFG, {})
    full = v.priors(fit, key)                         # (T, 15, 24) region hint repeated per cell
    return full[:, ::3, ::3]                          # back to (T, 5, 8)


def main():
    t0 = time.time()
    A.log(f"\n## Round 6 {time.strftime('%Y-%m-%d %H:%M')}: coarse-to-fine menu (regions first), B=16. "
          f"Prediction before running: loses to flat.")
    vc = A.Variant("c", "cell", CFG, {})
    flat, hier = {}, {}
    for thr in (0.05, 0.1, 0.2, 0.35):
        hier[thr] = []
    for lvl, held in A.LEVELS.items():
        fit = [k for k in A.KEYS_TRAIN if k not in held]
        for k in held:
            pr = vc.priors(fit, k)
            rh = region_hints(fit, k)
            ev = A.DATA[k]["cell"] > A.THR
            for st in range(0, len(ev) - A.EP + 1, A.EP):
                ep = (ev[st:st + A.EP], pr[st:st + A.EP])
                flat.setdefault("x", []).append(A.run(CFG, ep, 16))
                for thr in hier:
                    hier[thr].append(run_hier(replace(CFG, expand_reward=thr), ep, 16, rh[st:st + A.EP]))
    base = np.array(flat["x"])
    A.log(f"  flat menu: {np.nanmean(base):.3f}")
    for thr, v in hier.items():
        d = 100 * (np.array(v) - base)
        m = ~np.isnan(d)
        A.log(f"  coarse-to-fine, open parts at reward >= {thr}: {np.nanmean(v):.3f}  ({d[m].mean():+.1f} +- {d[m].std(ddof=1)/np.sqrt(m.sum()):.1f} pts vs flat)")
    A.log(f"R6 done ({time.time()-t0:.0f}s)")


if __name__ == "__main__":
    main()
