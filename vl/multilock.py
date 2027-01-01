"""Multi-target lock (Lucas 12-11): follow EVERY thing that looks like the target. When more than one is followed,
flag it ("something's off") and let motion decide: the one that moves relative to the WORLD is the player; one that
stays fixed to the world while the view pans is background (a picture/sign) after a short glance (~0.3 s)."""
import numpy as np, cv2
from lock import _mask

def peaks(f, t, m, thr, nmax=6, h=16):
    res = np.nan_to_num(cv2.matchTemplate(f, t, cv2.TM_CCOEFF_NORMED, mask=m), nan=0.0, posinf=0.0, neginf=0.0)
    out = []
    for _ in range(nmax):
        _, s, _, (mx, my) = cv2.minMaxLoc(res)
        if s < thr: break
        out.append((mx + h, my + h, s)); res[max(0, my - h):my + h, max(0, mx - h):mx + h] = 0
    return out

def multi_lock(frames, seed_xy, cam, size=32, thr=0.6, gate=30, glance=3, pan_min=1.0, still=1.5):
    h = size // 2; x, y = map(int, seed_xy)
    _H, _W = frames[0].shape[:2]; x, y = int(np.clip(x, h, _W - h)), int(np.clip(y, h, _H - h))   # crop must fit
    orig = frames[0][y - h:y + h, x - h:x + h]; om = _mask(orig)
    tracks = [dict(id=0, pts=[(0, x, y)], miss=0, static=0, bg=False)]; nid = 1; player = 0
    out, info = [(x, y)], []
    for i in range(1, len(frames)):
        cands = peaks(frames[i], orig, om, thr, h=h)
        used = set()
        for tr in tracks:                                    # each lock follows its own target (nearest, gated)
            _, px, py = tr['pts'][-1]
            if len(tr['pts']) > 1:                           # predict with own motion
                _, qx, qy = tr['pts'][-2]; px, py = 2 * px - qx, 2 * py - qy
            best = None
            for k, (cx, cy, s) in enumerate(cands):
                d = np.hypot(cx - px, cy - py)
                if k not in used and d < gate and (best is None or d < best[1]): best = (k, d)
            if best is None: tr['miss'] += 1; continue
            k = best[0]; used.add(k); cx, cy, _ = cands[k]; tr['pts'].append((i, cx, cy)); tr['miss'] = 0
            wx, wy = cx - cam[i][0], cy - cam[i][1]; _, ox, oy = tr['pts'][-2]
            owx, owy = ox - cam[i - 1][0], oy - cam[i - 1][1]
            pan = np.hypot(cam[i][0] - cam[i - 1][0], cam[i][1] - cam[i - 1][1])
            if pan > pan_min: tr['static'] = tr['static'] + 1 if np.hypot(wx - owx, wy - owy) < still else 0
            if tr['static'] >= glance: tr['bg'] = True     # fixed to the world while the view pans
        for k, (cx, cy, s) in enumerate(cands):              # new look-alikes get their own lock
            if k not in used: tracks.append(dict(id=nid, pts=[(i, cx, cy)], miss=0, static=0, bg=False)); nid += 1
        tracks = [t for t in tracks if t['miss'] <= 3]
        live = [t for t in tracks if t['miss'] == 0]
        cur = next((t for t in tracks if t['id'] == player), None)
        if cur is None or cur['bg']:                         # switch: the most recently moving non-bg lock near it
            ok = [t for t in live if not t['bg']]
            if ok:
                ref = out[-1]
                cur = min(ok, key=lambda t: np.hypot(t['pts'][-1][1] - ref[0], t['pts'][-1][2] - ref[1]))
                player = cur['id']
        if cur is not None and cur['miss'] == 0: out.append(cur['pts'][-1][1:])
        else: out.append(out[-1])
        info.append((i, len(live), sum(t['bg'] for t in live)))
    return np.array(out, float), info
