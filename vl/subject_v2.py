"""Subject finder v2 (Carlos). General laws only: no game knowledge, no colours, screen bands or coordinates.
Law: the camera follows its subject. Between frames, a world object shifts on screen by the camera's motion; the
subject keeps (roughly) its screen x while the camera moves. So each candidate is tested by finding its patch in the
next frame: did it move with the camera (world) or stay with the screen (followed)?
1. Candidates from several cues (union): colour pop-out, compact edge-dense components (desaturated icons),
   camera-compensated motion residual. The learned screen overlay (vl/overlay.py) and long thin shapes are rejected.
2. Follow score per candidate: patch match in the next frame inside a window covering both hypotheses; score by
   where the best match lands (near screen-still = followed, near camera shift = world object).
3. Multi-hypothesis tracking: Viterbi over candidates per frame (+ a 'none' state); emission = follow score,
   transition = screen-space continuity.
find_subject(frames) -> per-frame dict(x, y, w, h, mask) or None."""
import cv2, numpy as np
import overlay as O

MIN_A, MAX_FRAC, MAX_ASP = 40, 0.02, 3.0


def _components(m, img_area):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a < MIN_A or w * h > MAX_FRAC * img_area: continue
        if max(w, h) / max(min(w, h), 1) > MAX_ASP: continue
        out.append((x, y, w, h, lab == i))
    return out


def candidates(img, prev_gray=None, cam=(0.0, 0.0), ov=None):
    H, W = img.shape[:2]; area = H * W
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV); gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    masks = []
    # cue 1: colour pop-out (hue far from the scene's dominant hue)
    sat = hsv[..., 1] > 90
    if sat.any():
        dom = int(np.argmax(np.bincount(hsv[..., 0][sat], minlength=180)))
        dh = np.abs(((hsv[..., 0].astype(int) - dom + 90) % 180) - 90)
        masks.append(sat & (dh > 12) & (hsv[..., 2] > 70))
    # cue 2: compact edge-dense regions (works for colourless icons)
    e = cv2.Canny(gray, 60, 150)
    dens = cv2.blur(e.astype(np.float32) / 255, (9, 9))
    masks.append(dens > 0.25)
    # cue 3: camera-compensated change
    if prev_gray is not None:
        M = np.float32([[1, 0, cam[0]], [0, 1, cam[1]]])
        w = cv2.warpAffine(prev_gray, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
        r = np.abs(gray.astype(int) - w.astype(int)) > 40
        border = int(abs(cam[0])) + 4
        if cam[0] < 0: r[:, W - border:] = False
        else: r[:, :border] = False
        masks.append(r)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
    samp = lab[::97]
    _, _, dom = cv2.kmeans(samp, 3, None, (cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0), 2, cv2.KMEANS_PP_CENTERS)
    lab = lab.reshape(H, W, 3)
    out = []
    for m in masks:
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        for c in _components(m, area):
            if ov is not None and ov[c[1]:c[1] + c[3], c[0]:c[0] + c[2]].mean() > 0.3: continue
            mc = lab[c[4]].mean(0)                             # pop-out: colour distance from the scene's colours
            out.append(c + (float(np.min(np.linalg.norm(dom - mc, axis=1))) / 100.0,))
    # non-max suppression by box IoU, keep larger
    out.sort(key=lambda c: -c[2] * c[3]); keep = []
    for c in out:
        if all(_iou(c, k) < 0.4 and _inside(c, k) < 0.6 for k in keep): keep.append(c)   # a part is not an object
    return keep


def _inside(a, b):
    """Fraction of box a that lies inside box b."""
    ix = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])); iy = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    return ix * iy / max(a[2] * a[3], 1)


def _iou(a, b):
    ix = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])); iy = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    u = a[2] * a[3] + b[2] * b[3] - ix * iy
    return ix * iy / u if u else 0.0


def follow_score(g0, g1, c, cam, vmax=30):
    """Where does candidate c (frame 0) land in frame 1? Returns (score in [0,1], match quality).
    score ~1 if it stayed at screen x (followed), ~0 if it moved with the camera (world)."""
    x, y, w, h = c[:4]; H, W = g0.shape
    cx = abs(cam[0])
    if cx < 3: return 0.5, 0.0                                 # camera still: uninformative
    pad_x = int(cx) + 12
    x0, x1 = max(x - pad_x, 0), min(x + w + pad_x, W); y0, y1 = max(y - vmax, 0), min(y + h + vmax, H)
    t = g0[y:y + h, x:x + w]; win = g1[y0:y1, x0:x1]
    if t.size == 0 or win.shape[0] < h or win.shape[1] < w or t.std() < 4: return 0.5, 0.0
    r = cv2.matchTemplate(win, t, cv2.TM_CCOEFF_NORMED)
    _, mv, _, ml = cv2.minMaxLoc(r)
    dx = (x0 + ml[0]) - x                                      # screen displacement of the best match
    d_follow, d_world = abs(dx), abs(dx - cam[0])
    s = d_world / (d_follow + d_world + 1e-6)
    return float(s), float(mv)


def still_overlay(gray, cams, min_cam=3, min_edge=0.2, min_still=0.8):
    """Overlay law, per pixel: it has an edge and stays unchanged while the camera moves. Changing text counts
    (each glyph is still most of the time). Returned as a region (overlay text is a cluster)."""
    H, W = gray[0].shape; ec = np.zeros((H, W), np.float32); sc = np.zeros((H, W), np.float32); m = 0
    for i in range(1, len(gray)):
        if abs(cams[i][0]) < min_cam: continue
        e = cv2.dilate(cv2.Canny(gray[i], 60, 150), np.ones((3, 3), np.uint8)) > 0
        st = cv2.absdiff(gray[i], gray[i - 1]) < 15
        ec += e; sc += e & st; m += 1
    if m < 5: return np.zeros((H, W), bool)
    o = ((ec >= min_edge * m) & (sc >= min_still * ec)).astype(np.uint8)
    o = cv2.morphologyEx(o, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    return cv2.dilate(cv2.morphologyEx(o, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8)), np.ones((9, 9), np.uint8)).astype(bool)


def _chains(cands, cams=None, link=40.0, gap=3):
    """Link candidates frame to frame by screen position and size only (no hue: a subject can change colour).
    A link must fit 'stayed on screen' better than 'moved with the camera' (else world objects chain at speed)."""
    chains, open_ = [], []
    for i, cs in enumerate(cands):
        used = set(); nxt = []
        for ch in open_:
            j, b = ch[-1]
            best, bd = None, link
            for k, c in enumerate(cs):
                if k in used: continue
                r = (c[2] * c[3]) / max(b[2] * b[3], 1)
                if not 0.3 < r < 3.3: continue
                d = np.hypot(c[0] + c[2] / 2 - b[0] - b[2] / 2, c[1] + c[3] / 2 - b[1] - b[3] / 2)
                if cams is not None:
                    cx = sum(cams[q][0] for q in range(j + 1, i + 1))
                    if abs(cx) >= 3 and abs(c[0] + c[2] / 2 - b[0] - b[2] / 2 - cx) < abs(c[0] + c[2] / 2 - b[0] - b[2] / 2):
                        continue
                if d < bd: best, bd = k, d
            if best is not None: used.add(best); ch.append((i, cs[best]))
            nxt.append(ch)
        for k, c in enumerate(cs):
            if k not in used:
                ch = [(i, c)]; chains.append(ch); nxt.append(ch)
        open_ = [ch for ch in nxt if i - ch[-1][0] <= gap]
    return chains


def _score(ch, cams=None):
    """Followed subject: long-lived, stable screen x, compact, and it acts (moves vertically on screen).
    Camera law: per step a world object moves on screen by the camera shift, a followed subject by ~0."""
    xs = np.array([c[0] + c[2] / 2 for _, c in ch]); ys = np.array([c[1] + c[3] / 2 for _, c in ch])
    if len(ch) < 5 or ys.std() < 3: return -1e9
    if cams is not None:
        votes = []
        for (i0, a), (i1, b) in zip(ch[:-1], ch[1:]):
            cx = sum(cams[k][0] for k in range(i0 + 1, i1 + 1))
            if abs(cx) < 3: continue
            dx = (b[0] + b[2] / 2) - (a[0] + a[2] / 2)
            votes.append(abs(dx) < abs(dx - cx))
        if len(votes) >= 3 and np.mean(votes) < 0.7: return -1e9
    return len(ch) - 0.5 * xs.std()


def follow_evidence(cands, cams, win=3, tol=12, ytol=60):
    """Per candidate: in nearby frames, is there a candidate where a FOLLOWED object would be (same screen x,
    any y within ytol) vs where a WORLD object would be (x + camera shift, same y)? (followed - world) / pairs."""
    n = len(cands); ev = []
    for i in range(n):
        e = []
        for c in cands[i]:
            cx0, cy0 = c[0] + c[2] / 2, c[1] + c[3] / 2; f = w = m = 0
            for j in range(max(0, i - win), min(n, i + win + 1)):
                if j == i: continue
                a, b = (i, j) if j > i else (j, i)
                sx = sum(cams[q][0] for q in range(a + 1, b + 1)) * (1 if j > i else -1)
                sy = sum(cams[q][1] for q in range(a + 1, b + 1)) * (1 if j > i else -1)
                if abs(sx) < tol: continue                     # camera too slow to tell the two apart
                m += 1
                pts = [(d[0] + d[2] / 2, d[1] + d[3] / 2) for d in cands[j]]
                f += any(abs(px - cx0) < tol and abs(py - cy0) < ytol for px, py in pts)
                w += any(abs(px - cx0 - sx) < tol and abs(py - cy0 - sy) < tol for px, py in pts)
            e.append((f - w) / m if m else 0.0)
        ev.append(np.array(e))
    return ev


def viterbi(cands, emis, jump=50.0, none=-0.2, enter=-1.0):
    """Best path over candidates (+ a 'none' state): sum of emissions minus screen-space jumps."""
    n = len(cands); prev = np.append(emis[0], none); back = []
    for i in range(1, n):
        cs, cp = cands[i], cands[i - 1]; K, J = len(cs) + 1, len(cp) + 1
        tr = np.full((J, K), enter)
        tr[-1, -1] = 0.0
        if cs and cp:
            a = np.array([(c[0] + c[2] / 2, c[1] + c[3] / 2) for c in cs]); b = np.array([(c[0] + c[2] / 2, c[1] + c[3] / 2) for c in cp])
            tr[:-1, :-1] = -np.hypot(*(b[:, None, :] - a[None, :, :]).transpose(2, 0, 1)) / jump
        tot = prev[:, None] + tr; bp = tot.argmax(0); back.append(bp)
        prev = tot.max(0) + np.append(emis[i], none)
    k = int(prev.argmax()); path = [k]
    for bp in reversed(back): k = int(bp[k]); path.append(k)
    return path[::-1]


def find_subject(frames, pop_w=2.0, none=0.8):
    """frames: BGR, ideally >= 30 fps (motion evidence aliases when the camera moves ~a texture period per frame)."""
    n = len(frames)
    gray = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]
    ov = O.overlay_mask(frames[::2]) if n > 10 else None
    if ov is not None and ov.any():
        # overlay text is a cluster: changing digits sit beside the still labels the mask learned -> take the region
        ov = cv2.dilate(cv2.morphologyEx(ov.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8)),
                        np.ones((9, 9), np.uint8)).astype(bool)
    cams = [(0.0, 0.0)]
    for a, b in zip(gray[:-1], gray[1:]):
        (dx, dy), r = cv2.phaseCorrelate(a.astype(np.float32), b.astype(np.float32))
        cams.append((dx, dy) if r > 0.1 else cams[-1])
    still = still_overlay(gray, cams)
    ov = still if ov is None else (ov | still)
    cands = [candidates(frames[i], gray[i - 1] if i else None, cams[i], ov) for i in range(n)]
    emis = [e + pop_w * np.array([c[5] for c in cs]) for e, cs in zip(follow_evidence(cands, cams), cands)]
    path = viterbi(cands, emis, none=none)
    per = []
    for i, k in enumerate(path):
        if k < len(cands[i]):
            x, y, w, h, m = cands[i][k][:5]; per.append(dict(x=int(x), y=int(y), w=int(w), h=int(h), mask=m))
        else:
            per.append(None)
    return per
