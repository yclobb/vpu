"""Subject finder from SALIENCE (Lucas 2026-12-10): salient = 'moving against still, or not moving against moving';
colour counts 'but not as much as you think'; also size, brightness, physical action, stature.
Cues (all contrasts against the surround, no game knowledge, no assumed screen axis):
  MOTION  |flow - dominant flow| (optical flow): a still thing in a moving scene and a moving thing in a still one
  BRIGHT  centre-surround brightness difference
  COLOUR  centre-surround Lab chroma difference (low weight)
  STATURE compact objects, not layers (size filter + compactness)
  ACTION  the region's appearance changes frame to frame while it stays put (it does something)
Subject = the salient object the camera keeps revisiting: most-visited 2-D screen zone, then the most salient
blob near it each frame. Screen-fixed overlays (HUD) are masked: they never move while the camera does.
Frames are streamed twice through get_frames()."""
import cv2, numpy as np

OV_THR = 0.3           # fraction of camera-moving frames an edge must stay on the same pixel to count as overlay
OVERLAY = False       # B2 12-11: the screen-static-edge mask also erased the FOLLOWED subject (camera keeps it
                      # in place = 'static'): SuperTux ceiling 9->18/18; GD unchanged (region prior keeps HUD out)
SCALE = 0.5
W = dict(motion=1.0, bright=0.5, colour=0.2, action=0.5)
ZONE = 50          # px (full res) radius around the follow point


def _cs(x, k1=3, k2=21):
    """centre-surround contrast of a map"""
    return np.abs(cv2.GaussianBlur(x, (k1 | 1, k1 | 1), 0) - cv2.GaussianBlur(x, (k2 | 1, k2 | 1), 0))


def _norm(m):
    p = np.percentile(m, 99.5)
    return np.clip(m / (p + 1e-6), 0, 1)


def _frames_blobs(get_frames, use=W):
    out, prev, edges, moving = [], None, None, 0
    for f in get_frames():
        sm = cv2.resize(f, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_AREA)
        g = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY).astype(np.float32)
        bl = []
        if prev is not None and g.std() > 2:
            fl = cv2.calcOpticalFlowFarneback(prev[0], g, None, 0.5, 3, 15, 3, 5, 1.2, 0)
            dom = np.median(fl.reshape(-1, 2), axis=0)
            if np.hypot(*dom) > 0.5:
                e = cv2.Canny(g.astype(np.uint8), 60, 150) > 0
                edges = e.astype(np.float32) if edges is None else edges + e; moving += 1
            motion = _norm(cv2.GaussianBlur(np.linalg.norm(fl - dom, axis=2), (5, 5), 0))
            bright = _norm(_cs(g))
            lab = cv2.cvtColor(sm, cv2.COLOR_BGR2LAB).astype(np.float32)
            colour = _norm(_cs(lab[..., 1]) + _cs(lab[..., 2]))
            # action: change at the SAME screen place that the scene's own motion does not explain
            M = np.float32([[1, 0, dom[0]], [0, 1, dom[1]]])
            warped = cv2.warpAffine(prev[0], M, (g.shape[1], g.shape[0]), borderMode=cv2.BORDER_REPLICATE)
            action = _norm(cv2.GaussianBlur(np.minimum(np.abs(g - prev[0]), np.abs(g - warped)), (5, 5), 0))
            sal = (use.get("motion", 0) * motion + use.get("bright", 0) * bright + use.get("colour", 0) * colour
                   + use.get("action", 0) * action) / max(sum(use.values()), 1e-6)
            m = (sal > max(0.35, np.percentile(sal, 99))).astype(np.uint8)
            m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
            n, labm, st, _ = cv2.connectedComponentsWithStats(m)
            s = 1 / SCALE
            for i in range(1, n):
                x, y, ww, hh, a = st[i]
                # stature: an object, not a layer or a speck; compact (fills its box, not a long thin line)
                if not (6 <= a <= 0.02 * m.size) or a / (ww * hh) < 0.25 or max(ww, hh) / max(min(ww, hh), 1) > 4: continue
                bl.append(dict(x=int(x * s), y=int(y * s), w=int(ww * s), h=int(hh * s), area=int(a * s * s),
                               cx=(x + ww / 2) * s, cy=(y + hh / 2) * s, sal=float(sal[labm == i].mean())))
        out.append(bl); prev = (g,)
    if OVERLAY and edges is not None and moving >= 10:
        ov = cv2.dilate(((edges / moving) > OV_THR).astype(np.uint8), np.ones((9, 15), np.uint8)) > 0
        def on_ov(b):
            y0, x0 = int(b["y"] * SCALE), int(b["x"] * SCALE)
            return ov[y0:max(int((b["y"] + b["h"]) * SCALE), y0 + 1), x0:max(int((b["x"] + b["w"]) * SCALE), x0 + 1)].mean() > 0.3
        out = [[b for b in bl if not on_ov(b)] for bl in out]
    return out


def find_subject(get_frames, frame_w=480, frame_h=300, use=W):
    per = _frames_blobs(get_frames, use)
    # follow point: the 2-D screen zone the salient objects keep revisiting (no assumed axis)
    H = np.zeros((frame_h // 10 + 1, frame_w // 10 + 1))
    for bl in per:
        for b in bl: H[min(int(b["cy"] // 10), H.shape[0] - 1), min(int(b["cx"] // 10), H.shape[1] - 1)] += b["sal"]
    H = cv2.GaussianBlur(H, (7, 7), 0); py, px = np.unravel_index(np.argmax(H), H.shape)
    fx, fy = (px + 0.5) * 10, (py + 0.5) * 10
    # zone extent per axis = where the revisit map stays above half its peak (measured from the video, no axis assumed)
    def extent(line, k):
        on = np.nonzero(line >= 0.5 * line[k])[0]; return max(ZONE, (on.max() - on.min() + 1) * 10 / 2 + 10)
    RX, RY = extent(H[py, :], px), extent(H[:, px], py)
    picks = [None] * len(per)
    for i, bl in enumerate(per):
        cand = [b for b in bl if abs(b["cx"] - fx) < RX and abs(b["cy"] - fy) < RY]
        if cand: picks[i] = max(cand, key=lambda b: b["sal"] * b["area"] ** 0.5)
    for i, f in enumerate(get_frames()):
        b = picks[i]
        if b is None: continue
        crop = f[b["y"]:b["y"] + b["h"], b["x"]:b["x"] + b["w"]]
        if crop.size == 0: picks[i] = None; continue
        g = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        picks[i] = dict(x=b["x"], y=b["y"], w=b["w"], h=b["h"], area=b["area"],
                        hue=int(np.median(cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)[..., 0])), mask=g > max(30, np.percentile(g, 50)))
    return picks, (fx, fy, RX, RY)
