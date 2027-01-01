"""Does the target move differently from the background, in every kind of footage? No tracker involved.
At each hand mark: follow corner points 0.1 s forward (OpenCV LK flow, checked backwards), fit ONE camera motion with
RANSAC (shift+rotation+zoom, as BoT-SORT does), then compare leftover motion of points inside the target box vs outside.
AUC = chance that a random target point has more leftover motion than a random background point (0.5 = no signal)."""
import cv2, numpy as np
from eval_general import clips
def flow(a, b):
    ga, gb = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    cs = []                                            # corners per tile, so one busy area can't own the estimate
    for y in range(0, 300, 60):
        for x in range(0, 480, 60):
            c = cv2.goodFeaturesToTrack(ga[y:y + 60, x:x + 60], 12, 0.02, 4)
            if c is not None: cs.append(c.reshape(-1, 2) + (x, y))
    if not cs: return None
    p = np.float32(np.vstack(cs)).reshape(-1, 1, 2); kw = dict(winSize=(21, 21), maxLevel=4)
    q, s, _ = cv2.calcOpticalFlowPyrLK(ga, gb, p, None, **kw); r, s2, _ = cv2.calcOpticalFlowPyrLK(gb, ga, q, None, **kw)
    ok = (s.ravel() > 0) & (s2.ravel() > 0) & (np.linalg.norm((p - r).reshape(-1, 2), axis=1) < 1)
    return p.reshape(-1, 2)[ok], q.reshape(-1, 2)[ok]
def small(c):
    ok, f = c.read(); return cv2.resize(f, (480, 300), interpolation=cv2.INTER_AREA) if ok else None
for name, path, m in clips():
    c = cv2.VideoCapture(path); fps = c.get(5); R = []
    for t, (x0, y0, x1, y1) in m[::max(1, len(m) // 25)]:
        c.set(1, round(t * fps)); a = small(c); [c.grab() for _ in range(round(fps / 10) - 1)]; b = small(c)
        if a is None or b is None or a.mean() < 5 or b.mean() < 5: continue
        fl = flow(a, b)
        if fl is None or len(fl[0]) < 12: continue
        p, q = fl; M, inl = cv2.estimateAffinePartial2D(p, q, method=cv2.RANSAC, ransacReprojThreshold=2)
        if M is None: continue
        res = np.linalg.norm(p @ M[:, :2].T + M[:, 2] - q, axis=1); ins = (p[:, 0] >= x0) & (p[:, 0] <= x1) & (p[:, 1] >= y0) & (p[:, 1] <= y1)
        cam = np.linalg.norm(M @ (240, 150, 1) - (240, 150))
        if ins.sum() < 3 or (~ins).sum() < 10: R.append((cam, inl.mean(), np.nan, np.nan, np.nan)); continue
        auc = (res[ins][:, None] > res[~ins][None]).mean(); R.append((cam, inl.mean(), np.median(res[ins]), np.median(res[~ins]), auc))
    R = np.array(R, float)
    print(f'{name:13s} marks {len(R):2d} (target had enough points: {np.isfinite(R[:,4]).sum()}) | camera {np.nanmedian(R[:,0]):5.1f} px/0.1s | points agreeing on camera {100*np.median(R[:,1]):3.0f}% | leftover motion: target {np.nanmedian(R[:,2]):5.1f} px, background {np.nanmedian(R[:,3]):4.1f} px | AUC median {np.nanmedian(R[:,4]):.2f}, below 0.6 in {100*np.mean(R[np.isfinite(R[:,4]),4]<.6):.0f}%', flush=True)
