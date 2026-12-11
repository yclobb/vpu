"""Does coarse-to-fine pay when the menu is much larger? 10-px cells (48x30 = 1440 pieces), regions of 6x6 cells.
Same event rule (top 10% change, threshold from Riptide/Circacles), hints at 1/8 res, MRAI X3 episodes only."""
import cv2, numpy as np
from dataclasses import replace
from footage import CLIPS, HUD, W, H, comp_diff
from vpu_attention.searcher import AttentionSearcher, Config, Item
C2 = 10; GX2, GY2 = W // C2, H // C2; R2 = 6

def extract(key, fps_out=10.0):
    path, t0, t1 = CLIPS[key]; cap = cv2.VideoCapture(path); vfps = cap.get(5)
    cell, hint = [], []; prev = ps = None; t = t0
    while t < t1:
        cap.set(1, round(t * vfps)); ok, f = cap.read(); t += 1 / fps_out
        if not ok: break
        g = cv2.cvtColor(cv2.resize(f, (W, H), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        if g.std() < 8: prev = None; continue
        s = cv2.resize(g, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
        if prev is not None:
            d, _ = comp_diff(prev, g); d[HUD] = 0
            ds, _ = comp_diff(ps, s); hs = cv2.resize(HUD.astype(np.uint8), (W // 8, H // 8), interpolation=cv2.INTER_NEAREST).astype(bool); ds[hs] = 0
            up = cv2.resize(ds, (W, H), interpolation=cv2.INTER_LINEAR)
            cell.append(d.reshape(GY2, C2, GX2, C2).mean((1, 3))); hint.append(up.reshape(GY2, C2, GX2, C2).mean((1, 3)))
        prev, ps = g, s
    return np.array(cell), np.array(hint)

data = {k: extract(k) for k in ("1113", "1206", "1120", "1125")}
thr = np.percentile(np.concatenate([data[k][0].ravel() for k in ("1113", "1206")]), 90)
sc = np.percentile(np.concatenate([data[k][1].ravel() for k in ("1113", "1206")]), 99)
flat_items = [Item((y, x), (float(x), float(y))) for y in range(GY2) for x in range(GX2)]
hier_items = []
for ry in range(GY2 // R2):
    for rx in range(GX2 // R2):
        kids = [(y, x) for y in range(ry * R2, ry * R2 + R2) for x in range(rx * R2, rx * R2 + R2)]
        hier_items.append(Item(("r", ry, rx), (rx * R2 + 2.5, ry * R2 + 2.5), None, float(R2), kids))
hier_items += [Item((y, x), (float(x), float(y)), ("r", y // R2, x // R2)) for y in range(GY2) for x in range(GX2)]
cfg = Config(C=0.1, ell=1.4, stat_decay=0.5)   # ell doubled: same physical reach as 0.7 at 20-px cells

def run(ev, pr, B, hier, er=0.05):
    s = AttentionSearcher(hier_items if hier else flat_items, replace(cfg, expand_reward=er))
    rec = []
    for f in range(len(ev)):
        if hier:
            pri = {}
            for it in hier_items:
                if it.id[0] == "r": pri[it.id] = float(pr[f][it.id[1]*R2:(it.id[1]+1)*R2, it.id[2]*R2:(it.id[2]+1)*R2].mean())
                else: pri[it.id] = float(pr[f][it.id])
            s.begin_frame(pri, B); s.on_menu[:] = False
            for it in hier_items:
                if it.parent is None: s.on_menu[s.idx[it.id]] = True
        else:
            s.begin_frame(pr[f].ravel(), B)
        found = 0
        for _ in range(B):
            a = s.next_look()
            if a is None: break
            if a[0] == "r":
                s.report(a, float(ev[f][a[1]*R2:(a[1]+1)*R2, a[2]*R2:(a[2]+1)*R2].mean()))
            else:
                r = 1.0 if ev[f][a] else 0.0; found += r; s.report(a, r)
        n = ev[f].sum()
        if n <= 0.4 * ev[f].size: rec.append(found / n if n else 1.0)
    return np.mean(rec) if rec else np.nan

for B in (16, 64):
    fl, hi = [], []
    for k in ("1120", "1125"):
        ev = data[k][0] > thr; pr = np.clip(data[k][1] / sc, 0, 1)
        for st in range(0, len(ev) - 19, 20):
            fl.append(run(ev[st:st+20], pr[st:st+20], B, False)); hi.append(run(ev[st:st+20], pr[st:st+20], B, True))
    d = 100 * (np.array(hi) - np.array(fl)); m = ~np.isnan(d)
    print(f"1440 pieces, B={B}: flat {np.nanmean(fl):.3f}  coarse-to-fine {np.nanmean(hi):.3f}  ({d[m].mean():+.1f} +- {d[m].std(ddof=1)/np.sqrt(m.sum()):.1f})", flush=True)
