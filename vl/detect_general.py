"""General per-frame detector: frame -> VL, from general image laws only (no game knowledge, no fixed coordinates).
1. Background = the frame's dominant colour cluster (k-means in Lab).
2. Regions = connected areas of coherent colour, closed by strong edges (edge pixels split regions).
3. Each region -> the simplest VL shape that fits its mask (box / circle / triangle by IoU; line if thin).
4. Stroke if the region's boundary band has a consistent colour unlike its interior; gradient if the interior
   colour varies linearly along an axis.
5. Thin edge structures that enclose nothing are emitted as lines.
Draw order: large first, small on top."""
import cv2, numpy as np

P = dict(k=16, min_area=40, edge_lo=60, edge_hi=140, box_iou=0.80, tri_iou=0.75, circ_iou=0.80,
         grad_min=40, cover=False, edge_split=True, explain_d=60, ring_d=60, hom_d=50, hom_frac=0.3, hough=False, rings=True, edges=True, stroke_d=60, thin=4, bg_d=28, max_regions=400)


def _hex(c):
    b, g, r = [int(np.clip(v, 0, 255)) for v in c]
    return f"#{r:02X}{g:02X}{b:02X}"


def _quantise(img, k):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
    small = lab[:: 7]
    _, _, cen = cv2.kmeans(small, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 15, 1.0), 1,
                           cv2.KMEANS_PP_CENTERS)
    d = ((lab[:, None, :] - cen[None, :, :]) ** 2).sum(2)
    return d.argmin(1).reshape(img.shape[:2]), cen


def _fit(mask, x, y, w, h):
    """Best simple shape for a region mask (cropped to its bbox). Returns (kind, extra, iou)."""
    m = mask.astype(bool); area = m.sum(); box_iou = area / float(w * h)
    best = ("box", None, box_iou)
    if box_iou >= P["box_iou"]:
        return best
    # ellipse inscribed in the bbox
    ell = np.zeros_like(m, np.uint8); cv2.ellipse(ell, (w // 2, h // 2), (max(w // 2, 1), max(h // 2, 1)), 0, 0, 360, 1, -1)
    e = ell.astype(bool); ci = (m & e).sum() / float((m | e).sum() or 1)
    if ci > best[2]: best = ("circle", None, ci)
    # up / down triangles spanning the bbox (the shapes vl.py's poly draws)
    for st, pts in (("up", [(w / 2, 0), (w - 1, h - 1), (0, h - 1)]), ("down", [(0, 0), (w - 1, 0), (w / 2, h - 1)])):
        t = np.zeros_like(m, np.uint8); cv2.fillPoly(t, [np.int32(pts)], 1); tb = t.astype(bool)
        ti = (m & tb).sum() / float((m | tb).sum() or 1)
        if ti > best[2]: best = ("poly", st, ti)
    return best


def _rect_cover(m, x, y, w, h, depth):
    """Split a region's bbox until each piece is >= 80% filled (max depth 3 -> <= 8 boxes). Pieces are shrunk to
    their own content bbox."""
    sub = m[y:y + h, x:x + w]
    if sub.sum() == 0: return []
    ys, xs = np.nonzero(sub); x, y = x + xs.min(), y + ys.min(); w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    sub = m[y:y + h, x:x + w]
    if sub.mean() >= 0.8 or depth >= 3 or max(w, h) < 8: return [(x, y, w, h)]
    if w >= h:
        cols = sub.mean(0); cut = int(np.argmax(np.abs(np.diff(cols)))) + 1 if w > 2 else w // 2
        cut = cut if 0 < cut < w else w // 2
        return _rect_cover(m, x, y, cut, h, depth + 1) + _rect_cover(m, x + cut, y, w - cut, h, depth + 1)
    rows = sub.mean(1); cut = int(np.argmax(np.abs(np.diff(rows)))) + 1 if h > 2 else h // 2
    cut = cut if 0 < cut < h else h // 2
    return _rect_cover(m, x, y, w, cut, depth + 1) + _rect_cover(m, x, y + cut, w, h - cut, depth + 1)


def frame_to_vl(img):
    H, W = img.shape[:2]
    lab, cen = _quantise(img, P["k"])
    counts = np.bincount(lab.ravel(), minlength=P["k"])
    bgk = int(counts.argmax())
    bgc = img[lab == bgk].mean(0)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, P["edge_lo"], P["edge_hi"]) > 0
    lines = [f"box bg at (0, 0) size {W}x{H} fill {_hex(bgc)}"]
    shapes = []; explained = []
    near_bg = np.abs(img.astype(int) - bgc).max(2) < P["bg_d"]
    for ps in (0, 1):                                   # outlined shapes first, so their insides can be explained
        for c in range(P["k"]):
            if c == bgk: continue
            m = ((lab == c) & (~edges if P["edge_split"] else True)).astype(np.uint8)
            n, cc, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
            for i in range(1, n):
                x, y, w, h, a = st[i]
                if a < P["min_area"]: continue
                reg = cc[y:y + h, x:x + w] == i
                if near_bg[y:y + h, x:x + w][reg].mean() > 0.8: continue          # same look as the background
                pix = img[y:y + h, x:x + w][reg]; col = pix.mean(0)
                # a band that encloses holes is an outline (ring), not a filled shape
                inv = np.pad((~reg).astype(np.uint8), 1, constant_values=1)
                cv2.floodFill(inv, np.zeros((h + 4, w + 4), np.uint8), (0, 0), 0)
                holes = inv[1:-1, 1:-1].astype(bool)
                is_ring = bool(P["rings"] and holes.sum() > 1.0 * a and w >= 8 and h >= 8 and np.abs(col - bgc).max() > P["ring_d"])
                if is_ring != (ps == 0): continue
                cx, cy = x + w / 2, y + h / 2; skip = False
                for (ex, ey, ew, eh, c1, c2) in explained:     # inside an outlined shape and matching its own fill
                    if ex < cx < ex + ew and ey < cy < ey + eh and w * h < 0.5 * ew * eh:
                        u = (cy - ey) / max(eh, 1); pred = c1 * (1 - u) + c2 * u
                        if np.abs(col - pred).max() < P["explain_d"]: skip = True; break
                if skip: continue
                if min(w, h) <= P["thin"] and max(w, h) >= 4 * min(w, h):
                    shapes.append((a, f"line L{{i}} at ({x}, {y}) size {w}x{h} stroke {_hex(col)} {max(1, min(w, h))}"))
                    continue
                if is_ring:
                    bw = max(1, int(round(a / float(2 * (w + h)))))
                    inner = img[y:y + h, x:x + w][holes].mean(0)
                    hy = np.nonzero(holes.any(1))[0]; q = max(1, (hy[-1] - hy[0] + 1) // 4)
                    tp = img[y:y + h, x:x + w][:hy[0] + q][holes[:hy[0] + q]]; bt = img[y:y + h, x:x + w][hy[-1] + 1 - q:][holes[hy[-1] + 1 - q:]]
                    tex = ""
                    if len(tp) and len(bt) and np.abs(tp.mean(0) - bt.mean(0)).max() > P["grad_min"]:
                        tex = f" texture gradient linear 90 {_hex(tp.mean(0))} {_hex(bt.mean(0))}"
                    c1 = tp.mean(0) if tex else inner; c2 = bt.mean(0) if tex else inner
                    hyy, hxx = np.nonzero(holes); u = ((hyy - hyy.min()) / max(hyy.max() - hyy.min(), 1))[:, None]
                    resid = np.abs(img[y:y + h, x:x + w][holes] - (c1 * (1 - u) + c2 * u)).max(1)
                    if np.mean(resid > P["hom_d"]) > P["hom_frac"]:      # inside holds other things: just the outline
                        shapes.append((a * 0.5, f"box R at ({x}, {y}) size {w}x{h} fill #00000000 stroke {_hex(col)} {bw}"))
                        continue
                    shapes.append((a * 1.5, f"box R at ({x}, {y}) size {w}x{h} fill {_hex(inner)} stroke {_hex(col)} {bw}{tex}"))
                    explained.append((x, y, w, h, c1, c2))
                    continue
                kind, extra, fit = _fit(reg, x, y, w, h)
                if P["cover"] and fit < 0.6 and a >= 200:
                    for (bx, by, bw_, bh_) in _rect_cover(reg, 0, 0, w, h, 0):
                        sub = reg[by:by + bh_, bx:bx + bw_]
                        if sub.sum() < P["min_area"]: continue
                        shapes.append((sub.sum(), f"box R at ({x + bx}, {y + by}) size {bw_}x{bh_} fill {_hex(col)}"))
                    continue
                # boundary band: pixels just outside the region (dilated ring) that are edges
                ring = cv2.dilate(reg.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~reg
                y0, x0 = max(y - 2, 0), max(x - 2, 0)
                ringf = np.zeros((H, W), bool); ringf[y:y + h, x:x + w] = ring
                band = img[cv2.dilate(ringf.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & edges]
                stroke = ""
                if len(band) > 0.3 * (2 * (w + h)) and np.abs(band.mean(0) - col).max() > P["stroke_d"]:
                    stroke = f" stroke {_hex(np.median(band, 0))} 2"
                tex = ""
                if h >= 8 and kind == "box":
                    top = img[y:y + max(h // 4, 1), x:x + w][reg[:max(h // 4, 1)]]
                    bot = img[y + h - max(h // 4, 1):y + h, x:x + w][reg[h - max(h // 4, 1):]]
                    if len(top) and len(bot) and np.abs(top.mean(0) - bot.mean(0)).max() > P["grad_min"]:
                        tex = f" texture gradient linear 90 {_hex(top.mean(0))} {_hex(bot.mean(0))}"
                state = f" state {extra}" if extra == "down" else ""
                shapes.append((a, f"{kind} R at ({x}, {y}) size {w}x{h} fill {_hex(col)}{stroke}{tex}{state}"))
    # strong edge structures (outlines, thin bright lines) that no region carried: as line segments
    e8 = edges.astype(np.uint8)
    n, cc, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(e8, np.ones((2, 2), np.uint8)))
    for i in (range(1, n) if P["edges"] else []):
        x, y, w, h, a = st[i]
        if max(w, h) < 20 or a < 30: continue
        pix = img[cc == i]; col = np.median(pix, 0)
        if np.abs(col - bgc).max() < P["stroke_d"]: continue
        if w * h > 0 and a / float(w * h) > 0.35: continue                   # filled, not a line
        shapes.append((a * 0.5, f"box E at ({x}, {y}) size {w}x{h} fill #00000000 stroke {_hex(col)} 2"))
    if P["hough"]:                                       # straight strokes as line segments
        strong = edges & (np.abs(img.astype(int) - bgc).max(2) > P["stroke_d"])
        segs = cv2.HoughLinesP(strong.astype(np.uint8) * 255, 1, np.pi / 180, 20, minLineLength=15, maxLineGap=3)
        for (x1, y1, x2, y2) in ([] if segs is None else segs.reshape(-1, 4).tolist()):
            if x2 < x1: x1, y1, x2, y2 = x2, y2, x1, y1
            if y2 < y1 and abs(y2 - y1) > 2: continue        # rising to the right: VL lines can't express it
            y1, y2 = min(y1, y2), max(y1, y2)
            m = np.zeros((H, W), np.uint8); cv2.line(m, (int(x1), int(y1)), (int(x2), int(y2)), 1, 3)
            col = np.median(img[m.astype(bool) & strong], 0) if (m.astype(bool) & strong).any() else bgc
            L = float(np.hypot(x2 - x1, y2 - y1))
            shapes.append((L, f"line L{{i}} at ({x1}, {y1}) size {max(x2 - x1, 0)}x{max(y2 - y1, 0)} stroke {_hex(col)} 2"))
    shapes.sort(key=lambda s: -s[0])
    shapes = shapes[:P["max_regions"]]
    for j, (_, s) in enumerate(shapes):
        lines.append(s.replace(" R at", f" r{j} at").replace(" E at", f" e{j} at").replace(" L{i} at", f" l{j} at"))
    return "\n".join(lines)
