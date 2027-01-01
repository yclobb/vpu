"""Lock-on tracker (Lucas 12-11): lock the target; its centre can't change unless the whole object is re-acquired.
Lock = the object's OWN pixels (mask: pixels unlike the crop's border = background). Each frame: predict (last
velocity), search near the prediction; accept only if it matches the ORIGINAL lock (identity), else re-acquire wider,
else coast on the prediction. The working template refreshes only from confident matches."""
import sys, numpy as np, cv2

def _mask(c, thr=40):
    b = np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]]).astype(float)
    bg = np.median(b, 0)
    return ((np.abs(c.astype(float) - bg).max(2) > thr) * 255).astype(np.uint8)

def lock_track(frames, seed_xy, cam=None, size=32, win=30, keep=0.8, ident=0.7, bg_tol=3.0, bg_secs=3, verify=3, amax=14):
    """cam (n x 2, screen = world + cam): enables Lucas's check -- a lock that stays fixed to the WORLD while the
    camera pans is background (a picture, a sign): drop it and re-acquire something that moves in the world."""
    h = size // 2
    def crop(f, x, y):
        H, W = f.shape[:2]; x = int(np.clip(x, h, W - h)); y = int(np.clip(y, h, H - h))
        return f[y - h:y + h, x - h:x + h]
    x, y = map(int, seed_xy); orig = crop(frames[0], x, y); om = _mask(orig)
    tpl, tm = orig, om; vx = vy = 0.0
    out, scores, events = [(x, y)], [1.0], []
    def search(f, t, m, px, py, r):
        H, W = f.shape[:2]
        x0, y0 = max(0, int(px) - r - h), max(0, int(py) - r - h)
        x1, y1 = min(W, int(px) + r + h), min(H, int(py) + r + h)
        if x1 - x0 <= size or y1 - y0 <= size: return None, 0.0
        res = cv2.matchTemplate(f[y0:y1, x0:x1], t, cv2.TM_CCORR_NORMED, mask=m)
        res = np.nan_to_num(res, nan=0.0, posinf=0.0)
        _, s, _, (mx, my) = cv2.minMaxLoc(res)
        return (x0 + mx + h, y0 + my + h), s
    def world(i, p): return (p[0] - cam[i][0], p[1] - cam[i][1]) if cam is not None else p
    def animate_ahead(i, p, t, m):
        """follow candidate p for `verify` frames; True if it moves relative to the world (or no camera info)."""
        if cam is None: return True
        w0 = world(i, p); q = p
        for j in range(i + 1, min(len(frames), i + 1 + verify)):
            q, s = search(frames[j], t, m, q[0] + cam[j][0] - cam[j-1][0], q[1] + cam[j][1] - cam[j-1][1], 8)
            if q is None: return True
        w1 = world(j, q); pan = np.hypot(*(np.array(cam[j]) - np.array(cam[i])))
        return pan < bg_tol or np.hypot(w1[0] - w0[0], w1[1] - w0[1]) > bg_tol
    def reacquire(f, i, px, py, r=None):
        H, W = f.shape[:2]; r = r or win * 4
        px, py = np.clip(px, 0, W), np.clip(py, 0, H)
        x0, y0 = max(0, int(px) - r - h), max(0, int(py) - r - h); x1, y1 = min(W, int(px) + r + h), min(H, int(py) + r + h)
        if x1 - x0 <= size or y1 - y0 <= size: return None, 0
        res = np.nan_to_num(cv2.matchTemplate(f[y0:y1, x0:x1], orig, cv2.TM_CCORR_NORMED, mask=om), nan=0.0, posinf=0.0)
        for _ in range(5):                                  # best candidates in turn: look, then check it moves
            _, sc, _, (mx, my) = cv2.minMaxLoc(res)
            if sc < keep: break
            p = (x0 + mx + h, y0 + my + h)
            if animate_ahead(i, p, orig, om): return p, sc
            events.append((i, 'rejected-bg', round(sc, 3)))
            res[max(0, my - h):my + h, max(0, mx - h):mx + h] = 0
        return None, 0
    static_run = 0; wprev = world(0, (x, y))
    trust = dict(i=0, x=x, y=y, vx=0.0, vy=0.0)   # last position+motion known to be the moving object
    def near_prediction(f, px, py):
        """the eye won't accept a teleport: only candidates within `amax` px of the prediction (a speed change the
        object could physically make); among those, the best match."""
        H, W = f.shape[:2]; r = win
        x0, y0 = max(0, int(px) - r - h), max(0, int(py) - r - h); x1, y1 = min(W, int(px) + r + h), min(H, int(py) + r + h)
        if x1 - x0 <= size or y1 - y0 <= size: return None, 0
        res = np.nan_to_num(cv2.matchTemplate(f[y0:y1, x0:x1], tpl, cv2.TM_CCORR_NORMED, mask=tm), nan=0.0, posinf=0.0)
        yy, xx = np.mgrid[0:res.shape[0], 0:res.shape[1]]
        far = np.hypot(x0 + xx + h - px, y0 + yy + h - py) > amax
        res[far] = 0
        _, sc, _, (mx, my) = cv2.minMaxLoc(res)
        return (x0 + mx + h, y0 + my + h), sc
    for i in range(1, len(frames)):
        f = frames[i]
        p, s = near_prediction(f, x + vx, y + vy)
        _, so = search(f, orig, om, p[0], p[1], 2) if p else (None, 0)
        if p is not None and s >= keep and so >= ident and cam is not None:   # locked, but is it background?
            w = world(i, p); pan = np.hypot(cam[i][0] - cam[i-1][0], cam[i][1] - cam[i-1][1])
            static_run = static_run + 1 if (pan > 1 and np.hypot(w[0] - wprev[0], w[1] - wprev[1]) < 1.5) else 0
            wprev = w
            if static_run >= bg_secs:                       # fixed to the world while the view pans = part of the bg
                events.append((i, 'is-bg', static_run)); static_run = 0; s = 0
                k = i - trust['i']; x, y = trust['x'] + trust['vx'] * k, trust['y'] + trust['vy'] * k
                vx, vy = trust['vx'], trust['vy']
        if p is None or s < keep or so < ident:
            k = i - trust['i']                      # look where the player should be by now, not where the glance went
            if k <= 3:
                p2, s2 = reacquire(f, i, trust['x'] + trust['vx'] * k, trust['y'] + trust['vy'] * k)
            else:                                   # lost for more than a moment: scan the whole screen
                Hh, Ww = f.shape[:2]; p2, s2 = reacquire(f, i, Ww / 2, Hh / 2, r=max(Ww, Hh))
            if p2 is not None:
                p, s = p2, s2; tpl, tm = orig, om; events.append((i, 'relock', round(s2, 3)))
            else:
                Hh, Ww = f.shape[:2]; p = (int(np.clip(x + vx, 0, Ww)), int(np.clip(y + vy, 0, Hh))); s = 0; events.append((i, 'coast', round(so, 3)))
        elif s > 0.95 and so > ident:
            tpl = crop(f, *p); tm = _mask(tpl)
        nx, ny = p
        if events and events[-1][0] == i and events[-1][1] in ('relock', 'coast'):
            pass                                   # a re-grab or a guess says nothing about the object's speed
        else:
            vx, vy = 0.5 * vx + 0.5 * (nx - x), 0.5 * vy + 0.5 * (ny - y)
        x, y = nx, ny
        if cam is not None and static_run == 0 and s >= keep and not (events and events[-1][0] == i):
            trust.update(i=i, x=x, y=y, vx=vx, vy=vy)
        out.append((x, y)); scores.append(s)
    return np.array(out, float), np.array(scores), events
