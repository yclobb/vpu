"""Subject + states from general laws only (no game knowledge, no fixed screen bands, colours or mode names).
1. SUBJECT = the object the camera follows: among salient blobs (colour far from the frame's dominant colours),
   the one whose SCREEN position stays most stable while the camera moves. Any followed character in any video.
2. STATES = unsupervised clusters of the subject's own shape descriptor (aspect, solidity, size); emitted as
   s1..sk with the descriptor, so the reader (the LLM) does the naming.
Nothing here knows what game it is looking at."""
import cv2, numpy as np
SALIENCY = "lab"   # 'hue' = old rule (saturated + hue far from dominant hue)
LAB_FAR = 45.0      # Lab distance from the nearest dominant colour


def salient_blobs(img, min_area=30, max_frac=0.02):
    """Blobs whose colour is far from the frame's 3 dominant colours (scene) and that are small (objects)."""
    # colour pop-out: saturated pixels whose hue is far (circularly) from the scene's dominant hue
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    if SALIENCY == "hue":
        sat = hsv[..., 1] > 100
        dom = int(np.argmax(np.bincount(hsv[..., 0][sat], minlength=180))) if sat.any() else 0
        dh = np.abs(((hsv[..., 0].astype(int) - dom + 90) % 180) - 90)
        m = (sat & (dh > 20) & (hsv[..., 2] > 80)).astype(np.uint8)
    else:   # full colour (Lab): far from ALL of the frame's dominant colours -> white on red pops out too
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
        smp = lab[np.random.default_rng(0).choice(len(lab), 3000, replace=False)]
        _, _, cen = cv2.kmeans(smp, 3, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 2, cv2.KMEANS_PP_CENTERS)
        d = np.min(np.linalg.norm(lab[:, None, :] - cen[None], axis=2), axis=1).reshape(img.shape[:2])
        m = (d > LAB_FAR).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a >= min_area and a <= max_frac * img.shape[0] * img.shape[1]:
            hue = int(np.median(hsv[..., 0][lab == i]))
            out.append(dict(x=x, y=y, w=w, h=h, area=a, hue=hue, mask=(lab == i)))
    return out


def find_subject(frames, link=40.0):
    """Link salient blobs frame to frame (nearest in screen space, same hue +-10); the longest-lived chain with the
    smallest screen-x spread is the camera's subject. Returns per-frame blob dict or None."""
    chains = []                                   # each: list of (frame index, blob)
    open_ = []
    for i, f in enumerate(frames):
        bl = salient_blobs(f); used = set(); nxt = []
        for ch in open_:
            j, b = ch[-1]
            if i - j > 3: continue
            best, bd = None, link
            for k, c in enumerate(bl):
                if k in used or abs(c["hue"] - b["hue"]) > 10: continue
                dd = np.hypot(c["x"] + c["w"] / 2 - b["x"] - b["w"] / 2, c["y"] + c["h"] / 2 - b["y"] - b["h"] / 2)
                if dd < bd: best, bd = k, dd
            if best is not None:
                used.add(best); ch.append((i, bl[best])); nxt.append(ch)
            else:
                nxt.append(ch)
        for k, c in enumerate(bl):
            if k not in used:
                ch = [(i, c)]; chains.append(ch); nxt.append(ch)
        open_ = [ch for ch in nxt if i - ch[-1][0] <= 3]
    # score: frames covered, minus screen-x spread (a followed subject keeps its screen x)
    def score(ch):
        # followed subject: long-lived, stable screen x, compact, and it ACTS (moves on screen); static overlays
        # (HUD, frame bars) and long thin strips fail the last two
        xs = np.array([b["x"] + b["w"] / 2 for _, b in ch]); ys = np.array([b["y"] + b["h"] / 2 for _, b in ch])
        asp = np.median([max(b["w"], b["h"]) / max(min(b["w"], b["h"]), 1) for _, b in ch])
        if len(ch) < 5 or asp > 2.5 or ys.std() < 3: return -1e9
        return len(ch) - 0.5 * xs.std()
    # merge chains of the same hue/screen-x into one subject track (it flickers / changes shape)
    if not chains or max(map(score, chains)) <= -1e9: return [None] * len(frames)   # nothing subject-like: no subject
    best = max(chains, key=score)
    hue = best[0][1]["hue"]; xmed = np.median([b["x"] + b["w"] / 2 for _, b in best])
    per = [None] * len(frames)
    for ch in chains:
        h0 = ch[0][1]["hue"]; xm = np.median([b["x"] + b["w"] / 2 for _, b in ch])
        if abs(h0 - hue) <= 10 and abs(xm - xmed) <= 40 and score(ch) > -1e8:
            for i, b in ch:
                if per[i] is None or b["area"] > per[i]["area"]:
                    per[i] = b
    return per


def descriptor(b):
    cnts, _ = cv2.findContours(b["mask"].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:      # nothing to outline inside the box (dim or blank crop): solidity unknown -> treat the box as solid
        return np.array([b["w"] / max(b["h"], 1), 1.0, np.sqrt(b["w"] * b["h"]) / 30.0])
    c = max(cnts, key=cv2.contourArea); hull = cv2.contourArea(cv2.convexHull(c)) or 1
    return np.array([b["w"] / max(b["h"], 1), cv2.contourArea(c) / hull, np.sqrt(b["w"] * b["h"]) / 30.0])


def states(per, k_max=6, seed=0):
    """k-means over descriptors with k chosen by the elbow (gain < 15%); smoothed with a 3-frame majority."""
    idx = [i for i, b in enumerate(per) if b is not None]
    X = np.array([descriptor(per[i]) for i in idx], np.float32)
    best_lab, best_c, prev_e = None, None, None
    for k in range(1, min(k_max, len(X)) + 1):
        e, lab, cen = cv2.kmeans(X, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 1e-3), 5, cv2.KMEANS_PP_CENTERS)
        if prev_e is not None and e > 0.85 * prev_e:
            break
        best_lab, best_c, prev_e = lab.ravel(), cen, e
    lab = [None] * len(per)
    for j, i in enumerate(idx):
        lab[i] = int(best_lab[j])
    sm = lab[:]
    for i in range(1, len(lab) - 1):
        w = [l for l in lab[i - 1:i + 2] if l is not None]
        if w: sm[i] = max(set(w), key=w.count)
    return sm, best_c
