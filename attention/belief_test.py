"""End-to-end: the transcriber only gets fresh full-res pixels where the looker looked (B cells of 20x20), the 1/8
preview elsewhere; the belief image is carried with the camera. Score = foreground IoU (vl/evaluate.fg_mask) of the
belief vs the real frame, and mean abs error. Compares searcher / greedy (brightest hint) / random / preview-only."""
import sys, cv2, numpy as np
sys.path.insert(0, "../vl")
import footage as F, auto_train as A
from evaluate import fg_mask
from vpu_attention.searcher import AttentionSearcher, Config
STALE, SHARP_INIT = True, False
CFG = Config(C=0.02, ell=0.85, stat_decay=0.3, N0=2.0)
def frames(key, fps=10.0, n=120):
    path, t0, _ = F.CLIPS[key][:3]; cap = cv2.VideoCapture(path); vf = cap.get(5); out = []
    for i in range(n):
        cap.set(1, round((t0 + i / fps) * vf)); ok, f = cap.read()
        if not ok: break
        out.append(cv2.resize(f, (480, 300), interpolation=cv2.INTER_AREA))
    return out
def run(fr, policy, B, rng):
    belief = fr[0].copy() if SHARP_INIT else cv2.resize(cv2.resize(fr[0], (60, 37)), (480, 300)); prev = cv2.cvtColor(fr[0], cv2.COLOR_BGR2GRAY)
    s = AttentionSearcher(A.ITEMS, CFG) if (policy.startswith("searcher") or policy.startswith("split")) else None; ious, errs = [], []
    age = np.zeros((15, 24))
    sc = np.percentile(A.DATA["1113"]["cellhint"], 99)
    for f in fr[1:]:
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        d, (dx, dy) = F.comp_diff(prev, g)
        M = np.float32([[1, 0, dx], [0, 1, dy]]); belief = cv2.warpAffine(belief, M, (480, 300), borderMode=cv2.BORDER_REPLICATE)
        lo = cv2.resize(cv2.resize(f, (60, 37), interpolation=cv2.INTER_AREA), (480, 300))
        sm = cv2.resize(g, (60, 37)); sp = cv2.resize(prev, (60, 37)); hd = cv2.resize(np.abs(sm.astype(int) - sp.astype(int)).astype(np.float32), (480, 300))
        hint = np.clip(hd[:300, :480].reshape(15, 20, 24, 20).mean((1, 3)) / sc, 0, 1)
        perr = np.abs(cv2.resize(cv2.resize(belief, (60, 37), interpolation=cv2.INTER_AREA), (480, 300)).astype(int) - lo.astype(int)).mean(2)
        errhint = np.clip(perr.reshape(15, 20, 24, 20).mean((1, 3)) / 40, 0, 1)   # preview vs blurred belief
        age += 1
        stale = np.abs(belief.astype(int) - lo.astype(int)).mean(2) > 25          # preview says the belief is off
        if STALE: belief[stale] = lo[stale]
        if policy.endswith("+err"): hint = np.maximum(hint, errhint)
        if policy.endswith("+erronly"): hint = errhint
        if policy == "oldest":
            looks = [divmod(i, 24) for i in np.argsort(-(age.ravel() + rng.random(360) * 0.1))[:B]]
        Bs = B
        if policy.startswith("split"):                    # half coverage (oldest), half searcher
            frac = float(policy.split("-")[1]); nold = int(round(B * frac)); Bs = B - nold
            old_looks = [divmod(i, 24) for i in np.argsort(-(age.ravel() + rng.random(360) * 0.1))[:nold]]
        if policy == "oldest":
            pass
        elif policy.startswith("searcher") or policy.startswith("split"):
            s.begin_frame(hint.ravel(), Bs); looks = []
            for _ in range(Bs):
                a = s.next_look()
                if a is None: break
                y, x = a; looks.append(a)
                r = 1.0 if np.abs(f[y*20:y*20+20, x*20:x*20+20].astype(int) - belief[y*20:y*20+20, x*20:x*20+20].astype(int)).mean() > 12 else 0.0
                s.report(a, r)
        elif policy.startswith("greedy"):
            looks = [divmod(i, 24) for i in np.argsort(-hint.ravel())[:B]]
        elif policy == "random":
            looks = [divmod(i, 24) for i in rng.choice(360, B, replace=False)]
        else:
            looks = []
        if policy.startswith("split"): looks = looks + [l for l in old_looks if l not in looks]
        for y, x in looks: belief[y*20:y*20+20, x*20:x*20+20] = f[y*20:y*20+20, x*20:x*20+20]; age[y, x] = 0
        a, b = fg_mask(f), fg_mask(belief)
        ious.append(np.logical_and(a, b).sum() / max(np.logical_or(a, b).sum(), 1)); errs.append(np.abs(belief.astype(int) - f.astype(int)).mean())
        prev = g
    return np.mean(ious), np.mean(errs)
if __name__ == "__main__":
    for key in ("1120", "1113"):
        fr = frames(key)
        for B in (16, 32):
            row = []
            for pol in ("oldest", "searcher", "split-0.25", "split-0.5", "split-0.75"):
                iou, err = run(fr, pol, B, np.random.default_rng(0)); row.append(f"{pol} {iou:.3f}/{err:.1f}")
            print(f"{key} B={B}: " + "  ".join(row), flush=True)
