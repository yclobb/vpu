"""Train the transcriber to spend tokens where they matter (self-supervised, general).
Label per shape = how much the frame's score drops when that shape is removed (render-and-compare);
score = fg_iou - fg_err/255. A ridge model predicts that value from cheap shape features; pruning keeps shapes by
predicted value per token. Train: 1113/1120/1206 frames. Test: 1125 frames + fresh 07-24 (40-130 s).
Baselines: keep-all, prune-by-area (Lucas's rule: if the model wins, check why and whether it's test-specific)."""
import sys, cv2, numpy as np
sys.path.insert(0, "../attention")
import footage, vl, evaluate as E, transcribe_shapes as A

def grab(key, times):
    cap = cv2.VideoCapture(footage.CLIPS[key][0]); fps = cap.get(5); out = []
    for t in times:
        cap.set(1, round(t * fps)); ok, f = cap.read()
        if ok:
            f = cv2.resize(f, (480, 300), interpolation=cv2.INTER_AREA)
            if f.std() >= 8: out.append(f)
    return out

def frame_score(f, sc, keep=None):
    if keep is not None:
        sc = vl.Scene(palette=sc.palette, shapes=sc.shapes, order=[n for n in sc.order if n in keep])
    r = np.array(vl.render(sc, (480, 300)).convert("RGB"))[:, :, ::-1]
    a, b = E.fg_mask(f), E.fg_mask(r)
    iou = vl.iou(a, b); err = np.abs(r.astype(int) - f.astype(int)).mean(2)[a].mean() if a.any() else 0
    return iou - err / 255

def line_of(code, name):
    for l in code.splitlines():
        p = l.split()
        if len(p) > 1 and p[1] == name: return l
    return ""

def features(f, sc, code, fgm):
    bgc = np.median(f.reshape(-1, 3), 0)
    rows, names = [], []
    for n in sc.order:
        s = sc.shapes[n]
        if n == "bg": continue
        x0, y0 = int(max(s.x, 0)), int(max(s.y, 0)); x1, y1 = int(min(s.x + s.w, 480)), int(min(s.y + s.h, 300))
        area = max(x1 - x0, 0) * max(y1 - y0, 0)
        fgcov = fgm[y0:y1, x0:x1].mean() if area else 0
        col = np.array([int((s.fill or s.stroke or "#808080")[i:i + 2], 16) for i in (5, 3, 1)])
        contrast = np.abs(col - bgc).max() / 255
        kinds = [s.kind == k for k in ("box", "poly", "circle", "line")]
        toks = len(line_of(code, n).split())
        rows.append([np.log1p(area), fgcov, contrast, s.w / max(s.h, 1) > 3 or s.h / max(s.w, 1) > 3,
                     bool(s.stroke), bool(s.texture), *kinds, np.log1p(toks), np.log1p(area) * fgcov, contrast * fgcov])
        names.append(n)
    return np.array(rows, float), names

def build(frames, with_labels=True):
    X, Y, meta = [], [], []
    for fi, f in enumerate(frames):
        code = A.frame_to_vl(f); sc = vl.parse(code); fgm = E.fg_mask(f)
        x, names = features(f, sc, code, fgm)
        toks = np.array([len(line_of(code, n).split()) for n in names], float)
        y = np.zeros(len(names))
        if with_labels:
            full = frame_score(f, sc); allk = set(sc.order)
            for i, n in enumerate(names):
                y[i] = full - frame_score(f, sc, allk - {n})
        X.append(x); Y.append(y); meta.append((f, sc, code, names, toks))
    return X, Y, meta

def ridge(X, y, lam=1.0):
    mu, sd = X.mean(0), X.std(0) + 1e-9; Z = (X - mu) / sd
    w = np.linalg.solve(Z.T @ Z + lam * np.eye(Z.shape[1]), Z.T @ (y - y.mean()))
    return lambda Xn: ((Xn - mu) / sd) @ w + y.mean()

def frontier(meta, scorer, budgets):
    out = []
    for frac in budgets:
        sc_, tk = [], []
        for (f, sc, code, names, toks), v in zip(meta, scorer):
            order = np.argsort(-(v / np.maximum(toks, 1)))
            budget = frac * toks.sum(); keep, used = {"bg"}, 0
            for i in order:
                if used + toks[i] > budget: continue
                keep.add(names[i]); used += toks[i]
            sc_.append(frame_score(f, sc, keep)); tk.append(used)
        out.append((frac, float(np.mean(sc_)), float(np.mean(tk))))
    return out

if __name__ == "__main__":
    tr = sum([grab(k, footage.CLIPS[k][1] + 1.5 + 1.7 * np.arange(8)) for k in ("1113", "1120", "1206")], [])
    print("train frames", len(tr), flush=True)
    Xs, Ys, _ = build(tr); X, Y = np.vstack(Xs), np.concatenate(Ys)
    print("train shapes", len(Y), "label mean", Y.mean().round(5), "share of shapes with ~0 value", (np.abs(Y) < 1e-4).mean().round(2), flush=True)
    model = ridge(X, Y, lam=10.0)
    pred_tr = model(X); print("train corr", np.corrcoef(pred_tr, Y)[0, 1].round(3), flush=True)
    for name, fr in (("1125", grab("1125", footage.CLIPS["1125"][1] + 2 + 2 * np.arange(10))), ("07-24 fresh", grab("0724", np.arange(40, 130, 9)))):
        Xt, Yt, meta = build(fr)
        pm = [model(x) for x in Xt]; area = [x[:, 0] for x in Xt]
        print(f"{name}: test corr model {np.corrcoef(np.concatenate(pm), np.concatenate(Yt))[0, 1]:.3f}  area {np.corrcoef(np.concatenate(area), np.concatenate(Yt))[0, 1]:.3f}", flush=True)
        for lab, scr in (("model", pm), ("area", area), ("oracle", Yt)):
            fr_ = frontier(meta, scr, (1.0, 0.5, 0.3, 0.15))
            print(f"  {lab:6s} " + "  ".join(f"{int(b*100)}%: {s:.3f} @ {t:.0f}w" for b, s, t in fr_), flush=True)
