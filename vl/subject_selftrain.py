"""Self-trained subject finder (general; labels come from the video itself, no game knowledge).
1. Seeds: high-precision chains (player.find_subject: long-lived, screen-stable, compact, acting).
2. Small model: logistic regression on patch features (HSV histogram + 16x16 gradient histogram + size/aspect),
   positives = seed blobs, negatives = other candidate blobs in the same frames.
3. Detect: score every candidate blob in every frame; pick the best above threshold, with a continuity bonus."""
import cv2, numpy as np, player as P

def candidates(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV); sat = hsv[..., 1] > 90
    dom = int(np.argmax(np.bincount(hsv[..., 0][sat], minlength=180))) if sat.any() else 0
    dh = np.abs(((hsv[..., 0].astype(int) - dom + 90) % 180) - 90)
    m = (sat & (dh > 12) & (hsv[..., 2] > 70)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    return [dict(x=st[i][0], y=st[i][1], w=st[i][2], h=st[i][3], area=st[i][4], mask=(lab == i)) for i in range(1, n)
            if 25 <= st[i][4] <= 0.02 * img.shape[0] * img.shape[1]]

def feat(img, b):
    x, y, w, h = b["x"], b["y"], b["w"], b["h"]
    p = cv2.resize(img[y:y + h, x:x + w], (16, 16), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(p, cv2.COLOR_BGR2HSV)
    hh = np.histogram(hsv[..., 0], 12, (0, 180), weights=hsv[..., 1] / 255.)[0]; hh /= hh.sum() + 1e-9
    g = cv2.cvtColor(p, cv2.COLOR_BGR2GRAY).astype(float)
    gx, gy = cv2.Sobel(g, cv2.CV_64F, 1, 0), cv2.Sobel(g, cv2.CV_64F, 0, 1)
    ang = (np.arctan2(gy, gx) % np.pi); mag = np.hypot(gx, gy)
    go = np.histogram(ang, 8, (0, np.pi), weights=mag)[0]; go /= go.sum() + 1e-9
    return np.concatenate([hh, go, [np.log(w * h), np.log(w / max(h, 1)), hsv[..., 2].mean() / 255, hsv[..., 1].mean() / 255]])

def iou(a, b):
    ix = max(0, min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])); iy = max(0, min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"]))
    u = a["w"] * a["h"] + b["w"] * b["h"] - ix * iy
    return ix * iy / u if u else 0

def logreg(X, y, lam=1.0, it=300, lr=0.5):
    mu, sd = X.mean(0), X.std(0) + 1e-9; Z = (X - mu) / sd; w = np.zeros(Z.shape[1]); b = 0.0
    for _ in range(it):
        p = 1 / (1 + np.exp(-(Z @ w + b))); g = p - y
        w -= lr * (Z.T @ g / len(y) + lam * w / len(y)); b -= lr * g.mean()
    return lambda Xn: 1 / (1 + np.exp(-(((Xn - mu) / sd) @ w + b)))

def find_subject(frames, thr=0.5):
    seeds = P.find_subject(frames, link=60)
    X, y = [], []
    cands = [candidates(f) for f in frames]
    for f, s, cs in zip(frames, seeds, cands):
        if s is None: continue
        X.append(feat(f, s)); y.append(1)
        for c in cs:
            if iou(c, s) < 0.1: X.append(feat(f, c)); y.append(0)
    if sum(y) < 5: return seeds, 0
    model = logreg(np.array(X), np.array(y, float))
    out, prev = [], None
    for f, cs, s in zip(frames, cands, seeds):
        if s is not None:
            out.append(s); prev = s; continue
        if not cs: out.append(None); continue
        p = model(np.array([feat(f, c) for c in cs]))
        if prev is not None:
            d = np.array([np.hypot(c["x"] - prev["x"], c["y"] - prev["y"]) for c in cs]); p = p * np.exp(-d / 150)
        k = int(np.argmax(p))
        if p[k] >= thr: out.append(cs[k]); prev = cs[k]
        else: out.append(None)
    return out, int(sum(y))
