"""Subject finder from motion only (no colour, no game knowledge).
Law: the subject is what the camera FOLLOWS. Cancel the camera's motion (phase correlation): the world then lines
up with the previous frame, and what still differs moves on its own (subject, animated hazards, effects).
Of those, the subject is the one that keeps reappearing at the SAME screen x for most of the video (the camera
keeps it there), while world things scroll through every x. Screen-static overlays (HUD) never differ at all.
Frames are streamed twice through get_frames() so long videos fit in memory."""
import cv2, numpy as np

OV_THR = 0.3           # fraction of camera-moving frames an edge must stay on the same pixel to count as overlay
OVERLAY = False       # B2 12-11: the screen-static-edge mask also erased the FOLLOWED subject (camera keeps it
                      # in place = 'static'): SuperTux ceiling 9->18/18; GD unchanged (region prior keeps HUD out)
SCALE = 0.5            # work at half resolution
RES_MIN = 30           # residual (0-255) that counts as 'moves on its own'
ZONE = 40              # px (full res) around the follow column
BG = "prev"            # "median" = 8-frame aligned world model (better on dark Slaughterhouse 8 vs 7/19, collapses on parallax 1206 0/21)
STATURE = True         # keep only object-like blobs (not long thin trails/lines)
NBG = 8                # frames in the world model
PICK = "max"           # "cont" = nearest to last y; "max" = strongest residual blob in the column each frame


def _gray(f):
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    return cv2.resize(g, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_AREA).astype(np.float32)


def _blobs(get_frames):
    """Per frame: blobs of camera-compensated residual (full-res boxes + local masks)."""
    out, prev = [], None; edges = None; moving = 0; hist = []
    for f in get_frames():
        g = _gray(f); bl = []
        if prev is not None and g.std() > 2:
            (dx, dy), r = cv2.phaseCorrelate(prev, g)
            if r < 0.1: dx = dy = 0.0                     # no reliable shift: plain difference
            if np.hypot(dx, dy) > 1.0:                    # camera moving: count screen-fixed edges (overlay)
                e = cv2.Canny(g.astype(np.uint8), 60, 150) > 0
                edges = e.astype(np.float32) if edges is None else edges + e; moving += 1
            M = np.float32([[1, 0, dx], [0, 1, dy]])
            w = cv2.warpAffine(prev, M, (g.shape[1], g.shape[0]), borderMode=cv2.BORDER_REPLICATE)
            if BG == "median":
                # world model: past frames aligned to NOW by their accumulated camera shift; the per-pixel median
                # keeps the world (it lines up) and erases whatever moves relative to it (the subject)
                hist = [(h, o + np.array([dx, dy])) for h, o in hist][-(NBG - 1):] + [(prev, np.array([dx, dy]))]
                al = [cv2.warpAffine(h, np.float32([[1, 0, o[0]], [0, 1, o[1]]]), (g.shape[1], g.shape[0]),
                                     borderMode=cv2.BORDER_REPLICATE) for h, o in hist]
                w = np.median(np.stack(al + [g]), axis=0) if len(al) >= 3 else w
            res = cv2.GaussianBlur(np.abs(g - w), (5, 5), 0)
            m = (res > RES_MIN).astype(np.uint8)
            m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
            n, lab, st, _ = cv2.connectedComponentsWithStats(m)
            area_max = 0.03 * m.size
            for i in range(1, n):
                x, y, ww, hh, a = st[i]
                # stature (Lucas): an object, not a line or a smear: bounded elongation, fills enough of its box
                if 6 <= a <= area_max and (not STATURE or (max(ww, hh) / max(min(ww, hh), 1) <= 4 and a / (ww * hh) >= 0.25)):
                    s = 1 / SCALE
                    bl.append(dict(x=int(x * s), y=int(y * s), w=int(ww * s), h=int(hh * s), area=int(a * s * s),
                                   cx=(x + ww / 2) * s, cy=(y + hh / 2) * s, res=float(res[lab == i].mean())))
        out.append(bl); prev = g
    if OVERLAY and edges is not None and moving >= 10:
        # overlay = edges that stay at the same screen spot while the camera moves (HUD text, counters, bars),
        # dilated so a changing counter's digits are covered by its static neighbours
        ov = cv2.dilate(((edges / moving) > OV_THR).astype(np.uint8), np.ones((9, 15), np.uint8)) > 0
        s = 1 / SCALE
        def on_overlay(b):
            y0, y1 = int(b["y"] / s), max(int((b["y"] + b["h"]) / s), int(b["y"] / s) + 1)
            x0, x1 = int(b["x"] / s), max(int((b["x"] + b["w"]) / s), int(b["x"] / s) + 1)
            return ov[y0:y1, x0:x1].mean() > 0.3
        out = [[b for b in bl if not on_overlay(b)] for bl in out]
    return out


def find_subject(get_frames, frame_w=480):
    """Returns per-frame dict(x, y, w, h, area, hue, mask) like player.find_subject, or None where not seen."""
    per_blobs = _blobs(get_frames)
    # follow column: residual-weighted histogram of blob centre x over the whole video
    bins = np.zeros(frame_w // 8 + 2)
    for bl in per_blobs:
        for b in bl: bins[min(int(b["cx"] // 8), len(bins) - 1)] += b["area"] ** 0.5
    bins = np.convolve(bins, np.ones(5) / 5, "same")
    x0 = (np.argmax(bins) + 0.5) * 8
    picks, last_y = [None] * len(per_blobs), None
    for i, bl in enumerate(per_blobs):
        near = [b for b in bl if abs(b["cx"] - x0) < ZONE]
        if not near: continue
        if last_y is None or PICK == "max": b = max(near, key=lambda b: b["area"] * b["res"])
        else: b = min(near, key=lambda b: abs(b["cy"] - last_y) - 0.02 * b["area"] ** 0.5)
        picks[i] = b; last_y = b["cy"]
    # second pass: attach hue + local mask from the real frame (what player.states needs)
    for i, f in enumerate(get_frames()):
        b = picks[i]
        if b is None: continue
        crop = f[b["y"]:b["y"] + b["h"], b["x"]:b["x"] + b["w"]]
        if crop.size == 0: picks[i] = None; continue
        hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV); g = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        mk = g > max(30, np.percentile(g, 50))          # box-local mask (memory: long videos)
        picks[i] = dict(x=b["x"], y=b["y"], w=b["w"], h=b["h"], area=b["area"], hue=int(np.median(hsv[..., 0])), mask=mk)
    return picks, x0
