"""Transcriber A: frame -> VL by semantic layers (GD footage, also generic enough for flat 2D games).
1 background: dominant colour + coarse panels (objects inpainted away, quantised, covered by few rectangles)
2 dark solids (blocks, spikes): dark mask -> triangle (poly, up/down) or rectangle cover, white glow as stroke
3 items (orbs, portals, player, text): bright/saturated pixels far from the background -> circle or box
Each layer is drawn after the one before."""
import cv2, numpy as np

P = dict(grad=1, glow_rel=1, grad_min=60, glow_ring=0.15, band_w=0.5, merge_gap=6, min_len=40, panel_d=40, pad=2, tri_iou=0.75, enc_v=130, dark_v=100, item_d=90, min_area=40, solid=0.8, split_min=120, depth=5,
         bg_k=3, bg_cell=20, bg_min=1200, stroke=2.0)

def hexc(c):
    b, g, r = [int(round(v)) for v in c]
    return f"#{r:02X}{g:02X}{b:02X}"

def rect_cover(m, x0=0, y0=0, depth=None, solid=None, split_min=None):
    depth = P["depth"] if depth is None else depth
    solid = P["solid"] if solid is None else solid
    split_min = P["split_min"] if split_min is None else split_min
    ys, xs = np.nonzero(m)
    if len(ys) == 0:
        return []
    y1, y2, x1, x2 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    m = m[y1:y2, x1:x2]; h, w = m.shape; x0 += x1; y0 += y1
    if m.mean() >= solid or m.sum() < split_min or depth == 0:
        return [(x0, y0, w, h)]
    if w >= h:
        prof = m.mean(0); lo, hi = max(1, w // 6), w - max(1, w // 6)
        c = lo + int(np.argmin(prof[lo:hi])) if hi > lo else w // 2
        return rect_cover(m[:, :c], x0, y0, depth - 1, solid, split_min) + rect_cover(m[:, c:], x0 + c, y0, depth - 1, solid, split_min)
    prof = m.mean(1); lo, hi = max(1, h // 6), h - max(1, h // 6)
    c = lo + int(np.argmin(prof[lo:hi])) if hi > lo else h // 2
    return rect_cover(m[:c], x0, y0, depth - 1, solid, split_min) + rect_cover(m[c:], x0, y0 + c, depth - 1, solid, split_min)

_TRI = {}
def _tri_mask(h, w, up):
    key = (h, w, up)
    if key not in _TRI:
        yy, xx = np.mgrid[0:h, 0:w]
        f = (yy + 0.5) / h if up else 1 - (yy + 0.5) / h       # half-width fraction at this row
        _TRI[key] = np.abs(xx + 0.5 - w / 2) <= f * w / 2
    return _TRI[key]

def triangle(m):
    """'up'/'down' if m (cropped) matches a triangle with IoU >= tri_iou."""
    h, w = m.shape
    if h < 7 or w < 7 or not 0.4 < h / w < 2.5:
        return None
    best, which = 0, None
    for up in (True, False):
        t = _tri_mask(h, w, up)
        iou = (t & m).sum() / max(1, (t | m).sum())
        if iou > best: best, which = iou, ("up" if up else "down")
    return which if best >= P["tri_iou"] else None

def shape_cover(m, x0=0, y0=0, depth=None):
    """Like rect_cover, but a piece that is a triangle stays a triangle. Yields (kind, x, y, w, h, tri)."""
    depth = P["depth"] if depth is None else depth
    ys, xs = np.nonzero(m)
    if len(ys) == 0:
        return []
    y1, y2, x1, x2 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    m = m[y1:y2, x1:x2]; h, w = m.shape; x0 += x1; y0 += y1
    t = triangle(m)
    if t:
        return [("poly", x0, y0, w, h, t)]
    if m.mean() >= P["solid"] or m.sum() < P["split_min"] or depth == 0:
        return [("box", x0, y0, w, h, None)]
    if w >= h:
        prof = m.mean(0); lo, hi = max(1, w // 6), w - max(1, w // 6)
        c = lo + int(np.argmin(prof[lo:hi])) if hi > lo else w // 2
        return shape_cover(m[:, :c], x0, y0, depth - 1) + shape_cover(m[:, c:], x0 + c, y0, depth - 1)
    prof = m.mean(1); lo, hi = max(1, h // 6), h - max(1, h // 6)
    c = lo + int(np.argmin(prof[lo:hi])) if hi > lo else h // 2
    return shape_cover(m[:c], x0, y0, depth - 1) + shape_cover(m[c:], x0, y0 + c, depth - 1)

def segments(m, x0=0, y0=0, depth=6):
    """Thin mask -> straight pieces (x1, y1, x2, y2, thickness). Split until the pixels fit a line."""
    ys, xs = np.nonzero(m)
    if len(ys) < 6:
        return []
    pts = np.stack([xs, ys], 1).astype(float); c = pts.mean(0)
    u, sv, vt = np.linalg.svd(pts - c, full_matrices=False)
    d = vt[0]; resid = np.abs((pts - c) @ vt[1])
    if resid.mean() < 1.5 or depth == 0:
        t = (pts - c) @ d
        a, b = c + d * t.min(), c + d * t.max()
        thick = max(1.0, 2 * resid.mean() + 1)
        return [(x0 + a[0], y0 + a[1], x0 + b[0], y0 + b[1], thick)]
    t = (pts - c) @ d; cut = np.median(t)
    out = []
    for side in (t <= cut, t > cut):
        mm = np.zeros_like(m); mm[ys[side], xs[side]] = True
        out += segments(mm, x0, y0, depth - 1)
    return out

def is_thin(m):
    """True if the part is a line rather than an area: few pixels per unit of length."""
    a = m.sum(); h, w = m.shape
    return a / max(h, w) < 5 and (m.mean() < 0.35 or min(h, w) <= 4)

def merge_boxes(sol, gap, tol=3):
    """Merge boxes that sit side by side (same top and height) or stacked (same left and width)."""
    boxes = [list(b) for b in sol if b[0] == "box"]; rest = [b for b in sol if b[0] != "box"]
    changed = True
    while changed:
        changed = False
        for i in range(len(boxes)):
            for j in range(len(boxes)):
                if i == j or boxes[i] is None or boxes[j] is None: continue
                a, b = boxes[i], boxes[j]
                side = abs(a[2] - b[2]) <= tol and abs(a[4] - b[4]) <= tol and 0 <= b[1] - (a[1] + a[3]) <= gap
                stack = abs(a[1] - b[1]) <= tol and abs(a[3] - b[3]) <= tol and 0 <= b[2] - (a[2] + a[4]) <= gap
                if side or stack:
                    x, y = min(a[1], b[1]), min(a[2], b[2])
                    x2, y2 = max(a[1] + a[3], b[1] + b[3]), max(a[2] + a[4], b[2] + b[4])
                    wa, wb = a[3] * a[4], b[3] * b[4]
                    ca, cb = np.asarray(a[5], float), np.asarray(b[5], float)
                    if ca.shape != cb.shape:                       # gradient + flat: keep the gradient's ends
                        ca = ca if ca.ndim == 2 else np.stack([ca, ca]); cb = cb if cb.ndim == 2 else np.stack([cb, cb])
                    col = (ca * wa + cb * wb) / (wa + wb)
                    boxes[i] = ["box", x, y, x2 - x, y2 - y, col, None]; boxes[j] = None; changed = True
        boxes = [b for b in boxes if b is not None]
    return [tuple(b) for b in boxes] + rest

def layers(img):
    H, W = img.shape[:2]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    q = (img // 16).reshape(-1, 3); vals, cnt = np.unique(q, axis=0, return_counts=True)
    bgc = vals[cnt.argmax()] * 16 + 8
    dist = np.abs(img.astype(int) - bgc).max(2)
    bg_v = float(cv2.cvtColor(np.uint8([[bgc]]), cv2.COLOR_BGR2HSV)[0, 0, 2])
    dark = hsv[..., 2] < P["dark_v"]   # absolute: a relative threshold (0.5*bg V) broke blocks on the dark 07-24 theme
    # GD solids: a closed white glow outline around a dark->blue gradient. Solid = enclosed + outline.
    glow = (hsv[..., 1] < 170) & (hsv[..., 2] > 215)
    if P["glow_rel"]:
        # dark themes: thin outlines are only ~150-210 bright after downscaling; "much brighter than the bg" counts
        glow |= (hsv[..., 1] < 170) & (hsv[..., 2].astype(int) > bg_v + 100)
        dark &= dist > 40                                  # a dark background is not a solid
    n, cc, st, _ = cv2.connectedComponentsWithStats((~glow).astype(np.uint8), connectivity=4)
    border = set(np.unique(np.concatenate([cc[0], cc[-1], cc[:, 0], cc[:, -1]])))
    enclosed = np.zeros_like(glow)
    vals = hsv[..., 2]
    for i in range(1, n):
        if i in border or st[i, 4] < P["min_area"]: continue
        mi = cc == i
        if vals[mi].mean() < P["enc_v"]: enclosed |= mi
    dark = dark | enclosed
    dark = cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)

    # items: far from bg, not dark, and not the bg hue family (blue panels/ground share bg hue)
    hue_d = np.abs(hsv[..., 0].astype(int) - int(np.median(hsv[..., 0])))
    hue_d = np.minimum(hue_d, 180 - hue_d)
    item = (dist > P["item_d"]) & ~dark & (hue_d > 12) & (hsv[..., 1] > 90)
    item = cv2.morphologyEx(item.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
    white = (hsv[..., 1] < 70) & (hsv[..., 2] > 200)
    near_dark = cv2.dilate(dark.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    text = white & ~near_dark                              # white not hugging a block: text, lines, sparks
    out = {"bg": bgc, "panels": [], "solids": [], "items": []}
    # 1 background panels
    obj = cv2.dilate((dark | item | white).astype(np.uint8), np.ones((5, 5), np.uint8))
    clean = cv2.inpaint(img, obj, 3, cv2.INPAINT_TELEA)
    clean = cv2.blur(clean, (5, 5))
    off = np.abs(clean.astype(int) - bgc).max(2) > P["panel_d"]
    off = cv2.morphologyEx(off.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    out["lines"] = []
    n, cc, st, _ = cv2.connectedComponentsWithStats(off.astype(np.uint8), connectivity=8)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a < P["min_area"]: continue
        mi = cc[y:y+h, x:x+w] == i
        if is_thin(mi):
            col = np.median(clean[y:y+h, x:x+w][mi], 0)
            out["lines"] += [(*sg, col) for sg in segments(mi, x, y)]
            continue
        # thick: split thin rails off by opening, cover the body with rectangles
        body = cv2.morphologyEx(mi.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)).astype(bool)
        rails = mi & ~cv2.dilate(body.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        for (rx, ry, rw, rh) in rect_cover(body, x, y, solid=0.75, split_min=P["bg_min"]):
            if rw * rh < P["min_area"]: continue
            sub = body[ry-y:ry-y+rh, rx-x:rx-x+rw]
            out["panels"].append((rx, ry, rw, rh, np.median(clean[ry:ry+rh, rx:rx+rw][sub], 0)))
        n2, c2, s2, _ = cv2.connectedComponentsWithStats(rails.astype(np.uint8), connectivity=8)
        for j in range(1, n2):
            xx, yy, ww, hh, aa = s2[j]
            if aa < P["min_area"]: continue
            mj = c2[yy:yy+hh, xx:xx+ww] == j
            col = np.median(clean[y+yy:y+yy+hh, x+xx:x+xx+ww][mj], 0)
            out["lines"] += [(*sg, col) for sg in segments(mj, x + xx, y + yy)]
    # 2 dark solids
    n, cc, st, _ = cv2.connectedComponentsWithStats(dark.astype(np.uint8), connectivity=8)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a < P["min_area"]: continue
        m = cc[y:y+h, x:x+w] == i
        edge = x == 0 or y == 0 or x + w >= W or y + h >= H
        if w > P["band_w"] * W or edge:
            # GD solids carry a glow outline; vignettes/ground shading don't -> background region
            y0, y1, x0, x1 = max(0, y - 3), min(H, y + h + 3), max(0, x - 3), min(W, x + w + 3)
            full = np.zeros((y1 - y0, x1 - x0), bool); full[y - y0:y - y0 + h, x - x0:x - x0 + w] = m
            ring = cv2.dilate(full.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~full
            gr = glow[y0:y1, x0:x1][ring]
            if (gr.mean() if gr.size else 0.0) < P["glow_ring"]:
                for (rx, ry, rw, rh) in rect_cover(m, x, y, solid=0.7, split_min=P["bg_min"]):
                    if rw * rh >= P["min_area"]:
                        out["panels"].append((rx, ry, rw, rh, np.median(img[ry:ry+rh, rx:rx+rw].reshape(-1, 3), 0)))
                continue
        inner = m & (hsv[y:y+h, x:x+w, 2] < 160)
        col = img[y:y+h, x:x+w][inner].mean(0) if inner.any() else img[y:y+h, x:x+w][m].mean(0)
        for (k, rx, ry, rw, rh, t) in shape_cover(m, x, y):
            if rw * rh >= P["min_area"]:
                pd = P["pad"]
                c = col
                if P["grad"] and k == "box" and rh >= 8:
                    # measured top->bottom colour of the block body (glow excluded): GD blocks fade dark -> blue
                    body = img[ry:ry+rh, rx:rx+rw]; ok = ~glow[ry:ry+rh, rx:rx+rw]
                    q4 = max(1, rh // 4)
                    top, bot = body[:q4][ok[:q4]], body[-q4:][ok[-q4:]]
                    if len(top) and len(bot):
                        c1, c2 = np.median(top, 0), np.median(bot, 0)
                        if np.abs(c1 - c2).max() >= P["grad_min"]:
                            c = np.stack([c1, c2])
                out["solids"].append((k, rx - pd, ry - pd, rw + 2 * pd, rh + 2 * pd, c, t))
    if P["merge_gap"] > 0:
        out["solids"] = merge_boxes(out["solids"], P["merge_gap"])
    # 3 items
    n, cc, st, _ = cv2.connectedComponentsWithStats(item.astype(np.uint8), connectivity=8)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a < P["min_area"]: continue
        m = cc[y:y+h, x:x+w] == i
        col = img[y:y+h, x:x+w][m].mean(0)
        round_ = 0.62 < a / (w * h) < 0.9                       # circle kind draws an ellipse in its box
        out["items"].append(("circle" if round_ else "box", x, y, w, h, col, None))
    # 4 white text / thin lines: merge letters into words, cover with few rectangles
    tm = cv2.morphologyEx(text.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 9), np.uint8))
    out["text"] = []
    n, cc, st, _ = cv2.connectedComponentsWithStats(tm, connectivity=8)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a < P["min_area"]: continue
        m = text[y:y+h, x:x+w]
        col = img[y:y+h, x:x+w][m].mean(0) if m.any() else np.array([255, 255, 255])
        if is_thin(m):
            out["lines"] += [(*sg, col) for sg in segments(m, x, y)]
            continue
        wordy = w > 2 * h and h >= 8 and m.mean() < 0.6
        out["text"].append(("text" if wordy else "line", x, y, w, h, col, m.mean()))
    return out

def to_vl(L, W=480, H=300):
    lines = [f"region bg at (0, 0) size {W}x{H} fill {hexc(L['bg'])}"]
    for i, (x, y, w, h, c) in enumerate(sorted(L["panels"], key=lambda r: -r[2] * r[3])):
        lines.append(f"region p{i} at ({x}, {y}) size {w}x{h} fill {hexc(c)}")
    segs = [g for g in L.get("lines", []) if np.hypot(g[2] - g[0], g[3] - g[1]) >= P["min_len"]]
    for i, (x1, y1, x2, y2, th, c) in enumerate(segs):
        if abs(x2 - x1) < 2 or abs(y2 - y1) < 2:        # axis-aligned: a thin box (fewer words)
            x, y = min(x1, x2) - th / 2, min(y1, y2) - th / 2
            lines.append(f"box l{i} at ({x:.0f}, {y:.0f}) size {abs(x2-x1)+th:.0f}x{abs(y2-y1)+th:.0f} fill {hexc(c)}")
            continue
        if x2 < x1: x1, y1, x2, y2 = x2, y2, x1, y1      # left to right
        lines.append(f"line l{i} at ({x1:.0f}, {y1:.0f}) size {x2-x1:.0f}x{y2-y1:.0f} stroke {hexc(c)} {th:.0f}")
    for i, (k, x, y, w, h, c, t) in enumerate(L["solids"]):
        c = np.asarray(c, float)
        if c.ndim == 2 and k == "box":
            s = f"{k} b{i} at ({x}, {y}) size {w}x{h} texture gradient linear 90 {hexc(c[0])} {hexc(c[1])}"
        else:
            s = f"{k} b{i} at ({x}, {y}) size {w}x{h} fill {hexc(c if c.ndim == 1 else c.mean(0))}"
        if P["stroke"] > 0:
            s += " stroke #FFFFFF" + (f" {P['stroke']:g}" if P["stroke"] != 1 else "")
        if t == "down":
            s += " state down"
        lines.append(s)
    for i, (k, x, y, w, h, c, dens) in enumerate(L.get("text", [])):
        if k == "text":    # letters cover ~dens of the box: draw the box at the blended colour
            bgf = np.asarray(L["bg"], float); cb = bgf + (np.asarray(c, float) - bgf) * min(1.0, dens * 1.3)
            lines.append(f"text t{i} at ({x}, {y}) size {w}x{h} fill {hexc(cb)}")
        else:
            lines.append(f"box w{i} at ({x}, {y}) size {w}x{h} fill {hexc(c)}")
    for i, (k, x, y, w, h, c, _) in enumerate(L["items"]):
        lines.append(f"{k} o{i} at ({x}, {y}) size {w}x{h} fill {hexc(c)}")
    return "\n".join(lines)

def frame_to_vl(img):
    return to_vl(layers(img), img.shape[1], img.shape[0])


def frame_to_vl_v1(img):
    """Round-1 version (no gradients, absolute glow threshold), kept for comparison."""
    old = dict(P); P.update(grad=0, glow_rel=0, min_len=20)
    try:
        return frame_to_vl(img)
    finally:
        P.clear(); P.update(old)
