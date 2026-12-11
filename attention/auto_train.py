"""Auto-training rounds for the attention searcher on real GD footage.

Protocol (so the held-out test stays honest):
  * SELECTION uses leave-one-recording-out on the 3 training recordings (tune on 2, score the 3rd, rotate),
    at B = 16. A change is kept only if its paired gain over the current champion is > 2 SE.
  * Riptide 120 (1206) is scored for every champion AFTER selection and never used to choose.
Each round appends to auto_train_log.md.
"""
from __future__ import annotations

import itertools
import json
import sys
import time
from dataclasses import asdict, replace

import numpy as np

from footage import GX, GY
from vpu_attention.searcher import AttentionSearcher, Config, Item

LEVELS = {"mrai": ("1120", "1125"), "riptide": ("1113", "1206")}   # Riptide 120 = Circacles (Lucas)
KEYS_TRAIN, KEY_TEST = ("1113", "1120", "1125", "1206"), "0724"
EP, B_SEL, BUDGETS = 20, 16, (8, 16, 32)
CAMERA_FRAC = 0.4   # frames with more than this share of cells changing are camera/flash events
ITEMS = [Item((y, x), (float(x), float(y))) for y in range(GY) for x in range(GX)]
LOG = "auto_train_log.md"

DATA = {k: dict(np.load(f"footage_{k}.npz")) for k in (*KEYS_TRAIN, KEY_TEST)}
THR = np.percentile(np.concatenate([DATA[k]["cell"].ravel() for k in KEYS_TRAIN]), 90)


def log(msg):
    print(msg, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")


# ---------------- priors ("hint" features -> V_prior per cell) ----------------
def prior_region(d, scale):
    return np.clip(np.repeat(np.repeat(d["hint"], 3, 1), 3, 2) / scale["region"], 0, 1)


def prior_cell(d, scale):
    return np.clip(d["cellhint"] / scale["cell"], 0, 1)


def scales(keys):
    return {"region": np.percentile(np.concatenate([DATA[k]["hint"].ravel() for k in keys]), 99),
            "cell": np.percentile(np.concatenate([DATA[k]["cellhint"].ravel() for k in keys]), 99)}


def features(d):
    """Per-cell features for the learned prior (all from the low-res periphery or past frames)."""
    ch = d["cellhint"]
    reg = np.repeat(np.repeat(d["hint"], 3, 1), 3, 2)
    pad = np.pad(ch, ((0, 0), (1, 1), (1, 1)), mode="edge")
    nb = np.max(np.stack([pad[:, 1 + dy:1 + dy + GY, 1 + dx:1 + dx + GX]
                          for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy, dx) != (0, 0)]), 0)
    prev = np.concatenate([ch[:1], ch[:-1]], 0)                     # last frame's low-res change
    yy = np.broadcast_to(np.linspace(0, 1, GY)[None, :, None], ch.shape)
    xx = np.broadcast_to(np.linspace(0, 1, GX)[None, None, :], ch.shape)
    f = np.stack([np.log1p(ch), np.log1p(reg), np.log1p(nb), np.log1p(prev), yy, xx, yy * yy, xx * xx], -1)
    return f


def fit_logistic(keys, l2=1e-3, iters=300):
    X = np.concatenate([features(DATA[k]).reshape(-1, 8) for k in keys])
    y = np.concatenate([(DATA[k]["cell"] > THR).ravel() for k in keys]).astype(float)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Xn = np.c_[(X - mu) / sd, np.ones(len(X))]
    w = np.zeros(Xn.shape[1])
    for _ in range(iters):                                           # Newton steps (IRLS)
        p = 1 / (1 + np.exp(-Xn @ w))
        g = Xn.T @ (p - y) / len(y) + l2 * w
        Hm = (Xn * (p * (1 - p))[:, None]).T @ Xn / len(y) + l2 * np.eye(len(w))
        step = np.linalg.solve(Hm, g)
        w -= step
        if np.abs(step).max() < 1e-6:
            break
    return {"w": w, "mu": mu, "sd": sd}


def prior_learned(d, model):
    X = features(d).reshape(-1, 8)
    Xn = np.c_[(X - model["mu"]) / model["sd"], np.ones(len(X))]
    return (1 / (1 + np.exp(-Xn @ model["w"]))).reshape(-1, GY, GX)


# ---------------- evaluation ----------------
def episodes(key, prior):
    ev = DATA[key]["cell"] > THR
    return [(ev[s:s + EP], prior[s:s + EP]) for s in range(0, len(ev) - EP + 1, EP)]


def run(cfg, ep, B):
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
        if n <= CAMERA_FRAC * ev[f].size:              # whole-screen change = a camera event, not scored
            rec.append(found / n if n else 1.0)
    return float(np.mean(rec)) if rec else float("nan")


def greedy(ep, B):
    ev, pr = ep
    rec = []
    for f in range(len(ev)):
        pick = np.argsort(-pr[f].ravel(), kind="stable")[:B]
        n = ev[f].sum()
        if n <= CAMERA_FRAC * ev[f].size:
            rec.append(ev[f].ravel()[pick].sum() / n if n else 1.0)
    return float(np.mean(rec)) if rec else float("nan")


class Variant:
    """A full recipe: how the prior is made + the searcher constants (tuned inside each fold)."""

    def __init__(self, name, prior_kind, base: Config, grid: dict):
        self.name, self.prior_kind, self.base, self.grid = name, prior_kind, base, grid

    def priors(self, fit_keys, key):
        if self.prior_kind == "learned":
            return prior_learned(DATA[key], fit_logistic(fit_keys))
        sc = scales(fit_keys)
        return (prior_cell if self.prior_kind == "cell" else prior_region)(DATA[key], sc)

    def tune(self, fit_keys):
        eps = [e for k in fit_keys for e in episodes(k, self.priors(fit_keys, k))]
        best, bc = -1, self.base
        keys = list(self.grid)
        for vals in itertools.product(*(self.grid[k] for k in keys)):
            c = replace(self.base, **dict(zip(keys, vals)))
            r = np.nanmean([run(c, e, B_SEL) for e in eps])
            if r > best:
                best, bc = r, c
        return bc

    def cv_scores(self):
        """Per-episode recall on each held-out TRAINING recording (leave-one-recording-out)."""
        out = []
        for lvl, held in LEVELS.items():                      # leave-one-LEVEL-out
            fit = [k for k in KEYS_TRAIN if k not in held]
            cfg = self.tune(fit)
            for hold in held:
                out += [run(cfg, e, B_SEL) for e in episodes(hold, self.priors(fit, hold))]
        return np.array(out)

    def final_test(self):
        cfg = self.tune(KEYS_TRAIN)
        eps = episodes(KEY_TEST, self.priors(KEYS_TRAIN, KEY_TEST))
        res = {B: np.array([run(cfg, e, B) for e in eps]) for B in BUDGETS}
        gre = {B: np.array([greedy(e, B) for e in eps]) for B in BUDGETS}
        return cfg, res, gre


GRID = {"C": [0.0, 0.003, 0.01, 0.03, 0.1], "ell": [0.5, 0.7, 1.0, 1.5], "stat_decay": [0.0, 0.5, 0.8]}


def compare(champ: Variant, chall: Variant, champ_cv=None):
    a = champ.cv_scores() if champ_cv is None else champ_cv
    b = chall.cv_scores()
    m = ~np.isnan(a) & ~np.isnan(b)
    d = 100 * (b[m] - a[m])
    se = d.std(ddof=1) / np.sqrt(len(d))
    return a[m], b[m], d.mean(), se


def report_final(v: Variant):
    cfg, res, gre = v.final_test()
    for B in BUDGETS:
        m = ~np.isnan(res[B]) & ~np.isnan(gre[B])
        res[B], gre[B] = res[B][m], gre[B][m]
    cells = " / ".join(f"{res[B].mean():.3f}" for B in BUDGETS)
    g = " / ".join(f"{gre[B].mean():.3f}" for B in BUDGETS)
    lead = " / ".join(f"{100*(res[B]-gre[B]).mean():+.1f}+-{100*(res[B]-gre[B]).std(ddof=1)/np.sqrt(len(res[B])):.1f}" for B in BUDGETS)
    log(f"  final test on the 07-24 level (never used to choose): recall {cells} at B=8/16/32; "
        f"greedy with the same prior {g}; searcher lead {lead} pts")
    log(f"  constants: C={cfg.C} ell={cfg.ell} decay={cfg.stat_decay} N0={cfg.N0} plan_depth={cfg.plan_depth}")


def main():
    t0 = time.time()
    log(f"\n## Auto-training run {time.strftime('%Y-%m-%d %H:%M')}  (selection: leave-one-LEVEL-out MRAI X3 <-> Riptide/Circacles at B=16; keep if gain > 2 SE)")
    champ = Variant("R0 region hint (baseline)", "region", Config(), GRID)
    champ_cv = champ.cv_scores()
    log(f"R0 {champ.name}: CV recall {np.nanmean(champ_cv):.3f}  ({time.time()-t0:.0f}s)")
    report_final(champ)

    rounds = [
        Variant("R1 per-cell blurry hint", "cell", Config(), GRID),
        Variant("R2 learned prior (logistic on low-res + past frame + position)", "learned", Config(), GRID),
    ]
    for v in rounds:
        a, b, gain, se = compare(champ, v, champ_cv)
        keep = gain > 2 * se
        log(f"{v.name}: CV recall {b.mean():.3f} vs champion {a.mean():.3f}: {gain:+.1f} +- {se:.1f} pts -> {'KEEP' if keep else 'reject'}  ({time.time()-t0:.0f}s)")
        if keep:
            champ, champ_cv = v, b
            report_final(champ)

    # R3: finer constants + head-start strength around the champion
    fine = {"C": [0.0, 0.002, 0.005, 0.01, 0.02], "ell": [0.6, 0.7, 0.85, 1.0, 1.2],
            "stat_decay": [0.3, 0.5, 0.65], "N0": [0.5, 1.0, 2.0, 4.0]}
    v = Variant("R3 finer grid + head-start strength N0", champ.prior_kind, Config(), fine)
    a, b, gain, se = compare(champ, v, champ_cv)
    keep = gain > 2 * se
    log(f"{v.name}: CV recall {b.mean():.3f} vs {a.mean():.3f}: {gain:+.1f} +- {se:.1f} pts -> {'KEEP' if keep else 'reject'}  ({time.time()-t0:.0f}s)")
    if keep:
        champ, champ_cv = v, b
        report_final(champ)
    log(f"Champion after this run: {champ.name}  ({time.time()-t0:.0f}s total)")


if __name__ == "__main__":
    sys.exit(main())
