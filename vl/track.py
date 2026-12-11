"""Transcriber, time side (instance B): a clip -> ONE animated VL program.

Pipeline
1. Frames at `fps` over [t0, t1]; camera offset = running sum of phase-correlation shifts (screen = world + cam).
2. detect(img) -> list of shape dicts {kind, x, y, w, h, fill} in SCREEN coords (pluggable; default = v0 blobs).
3. Detections -> world coords; greedy tracking: match each detection to an open track with the same colour,
   similar size and nearest world centre (gate MATCH px). A track keeps a list of (frame, x, y, w, h).
4. Each track -> one shape. Static tracks (world position spread < STATIC px): declared once at the median world
   box. Moving tracks: declared at the first position + `anim` with move-to steps, simplified piecewise-linear
   (Douglas-Peucker on (t, x, y), tolerance SIMP px). Tracks that start late / end early get opacity 0 + fade.
5. Camera: per-frame pans merged into piecewise-linear segments (same velocity within VTOL px/frame).
6. Background: one wide box covering the world extent in the dominant colour (camera pans move everything).
"""
from __future__ import annotations

import sys

import cv2
import numpy as np

sys.path.insert(0, "../attention")
import footage  # noqa: E402
import transcribe  # noqa: E402
import vl  # noqa: E402
# vl_ext_B retired 2026-12-10: both its fixes (unstarted steps, opacity blending) are now in vl.py itself

W, H = 480, 300
MATCH = 25.0      # px, world-centre gate for continuing a track
STATIC = 6.0      # px, world spread below which a track is scenery
SIMP = 4.0        # px, Douglas-Peucker tolerance for moving tracks
VTOL = 1.5        # px/frame, camera velocity tolerance for merging pans
MIN_LIFE = 3      # frames a track must live to be emitted (1120 best at 3, 1113 at 2; see notes_B.md)
MOVE_NET = 12.0   # px, net world displacement (median of first/last 3) for a track to count as moving


def detect_v0(img):
    """v0 blob detector behind the shared interface."""
    sc = vl.parse("\n".join(transcribe.frame_to_vl(img)))
    out = []
    for n in sc.order:
        if n == "bg":
            continue
        s = sc.shapes[n]
        out.append(dict(kind=s.kind, x=s.x, y=s.y, w=s.w, h=s.h, fill=s.fill))
    bgs = sc.shapes["bg"]
    return out, bgs.fill


def read_frames(path, t0, t1, fps):
    cap = cv2.VideoCapture(path)
    vfps = cap.get(5)
    frames, times = [], []
    t = t0
    while t < t1 - 1e-9:
        cap.set(1, round(t * vfps))
        ok, f = cap.read()
        if not ok:
            break
        frames.append(cv2.resize(f, (W, H), interpolation=cv2.INTER_AREA))
        times.append(t - t0)
        t += 1.0 / fps
    return frames, times


def glitch_mask(frames, ratio=0.6):
    """True for capture glitches: frames drawn without the play layer (bright glow pixels < ratio x the local
    median). footage.py's std<8 test misses them because the background layer alone has texture."""
    b = np.array([(f.max(2) > 235)[16:].sum() for f in frames], float)
    med = np.array([np.median(b[max(0, i - 5):i + 6]) for i in range(len(b))])
    flat = np.array([cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)[16:].std() < 4 for f in frames])   # uniform = candidate
    cand = (b < ratio * med) | flat
    # a dropped frame BREAKS continuity: it differs from the frames on both sides much more than they differ from
    # each other. A dark or plain stretch that continues the video (a dark level) is content, not a glitch.
    sm = [cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)[16:], (32, 20), interpolation=cv2.INTER_AREA).astype(np.float32) for f in frames]
    out = np.zeros(len(frames), bool); i = 0
    while i < len(frames):
        if not cand[i]: i += 1; continue
        j = i
        while j + 1 < len(frames) and cand[j + 1]: j += 1
        lo, hi = i - 1, j + 1
        if lo >= 0 and hi < len(frames) and j - i < 10:
            ref = np.abs(sm[lo] - sm[hi]).mean()
            run = max(min(np.abs(sm[k] - sm[lo]).mean(), np.abs(sm[k] - sm[hi]).mean()) for k in range(i, j + 1))
            out[i:j + 1] = run > 2 * ref + 3
        i = j + 1
    return out


def camera_offsets(frames, good):
    """cam[i] = screen position of the world origin at frame i. Shifts measured between consecutive GOOD frames.
    Weak match (response < R_MIN): steady scroll (last velocity) if the content is explained, else a CUT.
    Returns cam (n x 2; glitch frames interpolated) and the list of cut frame indices (new segment starts)."""
    R_MIN, D_CUT = 0.3, 14.0
    idx = [i for i in range(len(frames)) if good[i]]
    g = {i: cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY).astype(np.float32) for i in idx}
    cam = {idx[0]: np.zeros(2)}
    vel = np.zeros(2)
    cuts = []
    for a, b in zip(idx[:-1], idx[1:]):
        (dx, dy), r = cv2.phaseCorrelate(g[a], g[b])
        gap = b - a
        if r >= R_MIN:
            vel = np.array([dx, dy]) / gap
            cam[b] = cam[a] + np.array([dx, dy])
            continue
        pred = vel * gap
        M = np.float32([[1, 0, pred[0]], [0, 1, pred[1]]])
        w = cv2.warpAffine(g[a], M, (W, H), borderMode=cv2.BORDER_REPLICATE)
        d = float(np.abs(g[b] - w)[16:].mean())
        if d > D_CUT:
            # a real cut never comes back; a flash / big in-scene change does. Look 2-6 good frames ahead: if any
            # matches the pre-change view under continued motion, this was not a cut.
            later = [j for j in idx if b < j <= b + 6][:4]
            back = False
            for j in later:
                (lx, ly), lr = cv2.phaseCorrelate(g[a], g[j])
                pj = vel * (j - a)
                if lr >= R_MIN and np.hypot(lx - pj[0], ly - pj[1]) < 40:
                    back = True; break
            # prefer continuity: a cut also changes the scene's palette; same palette = unknown camera motion
            ha = cv2.calcHist([frames[a]], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3)
            hb = cv2.calcHist([frames[b]], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3)
            same_palette = cv2.compareHist(cv2.normalize(ha, ha), cv2.normalize(hb, hb), cv2.HISTCMP_CORREL) > 0.5
            if back or same_palette:
                cam[b] = cam[a] + pred
                continue
            cuts.append(b)
            cam[b] = cam[a] + np.array([0.0, 4000.0])      # each segment lives 4000 px lower in the world
            vel = np.zeros(2)
        else:
            cam[b] = cam[a] + pred
    xs = np.array(idx)
    full = np.c_[np.interp(np.arange(len(frames)), xs, [cam[i][0] for i in idx]),
                 np.interp(np.arange(len(frames)), xs, [cam[i][1] for i in idx])]
    return full, cuts


def _hex(c):
    c = c.lstrip("#")
    return np.array([int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)], float)


def track(dets_per_frame, cam):
    tracks = []      # dict(fill, pts=[(i, x, y, w, h)], open=True)
    for i, dets in enumerate(dets_per_frame):
        used = set()
        for d in sorted(dets, key=lambda d: -d["w"] * d["h"]):
            wx, wy = d["x"] - cam[i][0], d["y"] - cam[i][1]
            cx, cy = wx + d["w"] / 2, wy + d["h"] / 2
            best, bd = None, MATCH
            for k, tr in enumerate(tracks):
                if k in used or tr["last"] < i - 2:
                    continue
                _, px, py, pw, ph = tr["pts"][-1]
                if np.abs(_hex(tr["fill"]) - _hex(d["fill"])).max() > 40:
                    continue
                if not (0.5 < (d["w"] * d["h"] + 1) / (pw * ph + 1) < 2.0):
                    continue
                dist = np.hypot(cx - (px + pw / 2), cy - (py + ph / 2))
                if dist < bd:
                    best, bd = k, dist
            if best is None:
                tracks.append(dict(fill=d["fill"], kind=d["kind"], pts=[(i, wx, wy, d["w"], d["h"])], last=i))
                used.add(len(tracks) - 1)
            else:
                tracks[best]["pts"].append((i, wx, wy, d["w"], d["h"]))
                tracks[best]["last"] = i
                used.add(best)
    return tracks


def dp(points, tol):
    """Douglas-Peucker on (t, x, y) rows: keep indices whose x/y deviate > tol from linear interpolation in t."""
    if len(points) <= 2:
        return list(range(len(points)))
    t, x, y = points[:, 0], points[:, 1], points[:, 2]
    a, b = 0, len(points) - 1
    span = t[b] - t[a] or 1e-9
    u = (t - t[a]) / span
    ex = x[a] + (x[b] - x[a]) * u
    ey = y[a] + (y[b] - y[a]) * u
    err = np.hypot(x - ex, y - ey)
    k = int(err.argmax())
    if err[k] <= tol:
        return [a, b]
    left = dp(points[:k + 1], tol)
    right = dp(points[k:], tol)
    return left[:-1] + [r + k for r in right]


def camera_lines(cam, times, good, cuts, tol=4.0):
    """Piecewise-linear camera within tol px (Douglas-Peucker on (t, x, y)) per segment; cuts are instant pans."""
    idx = [i for i in range(len(cam)) if good[i]]
    segs, cur = [], [idx[0]]
    for i in idx[1:]:
        if i in cuts:
            segs.append(cur)
            cur = [i]
        else:
            cur.append(i)
    segs.append(cur)
    lines = []
    for si, seg in enumerate(segs):
        if si > 0:
            a, b = segs[si - 1][-1], seg[0]
            dx, dy = cam[b] - cam[a]
            lines.append(f"camera at {times[b] - 0.01:.2f}s 0.01s linear {{ pan ({dx:.0f}, {dy:.0f}) }}")
        if len(seg) < 2:
            continue
        rows = np.c_[[times[i] for i in seg], cam[seg]]
        keep = dp(rows, tol)
        for a, b in zip(keep[:-1], keep[1:]):
            dx, dy = rows[b, 1:] - rows[a, 1:]
            if abs(dx) > 0.5 or abs(dy) > 0.5:
                lines.append(f"camera at {rows[a, 0]:.2f}s {rows[b, 0] - rows[a, 0]:.2f}s linear {{ pan ({dx:.0f}, {dy:.0f}) }}")
    return lines


def merge_static(tracks, iou_min=0.5):
    """Union tracks that are the same scenery object seen in pieces of time (detector flicker): same colour,
    world boxes overlapping. Moving tracks are left alone."""
    def box(tr):
        P = np.array(tr["pts"], float)
        x, y, w, h = np.median(P[:, 1]), np.median(P[:, 2]), np.median(P[:, 3]), np.median(P[:, 4])
        return x, y, x + w, y + h
    out = []
    for tr in tracks:
        if tr.get("moving"):
            out.append(tr)
            continue
        b = box(tr)
        hit = None
        for o in out:
            if o.get("moving") or np.abs(_hex(o["fill"]) - _hex(tr["fill"])).max() > 40:
                continue
            c = o["_box"]
            ix = max(0.0, min(b[2], c[2]) - max(b[0], c[0]))
            iy = max(0.0, min(b[3], c[3]) - max(b[1], c[1]))
            inter = ix * iy
            uni = (b[2] - b[0]) * (b[3] - b[1]) + (c[2] - c[0]) * (c[3] - c[1]) - inter
            if uni > 0 and inter / uni >= iou_min:
                hit = o
                break
        if hit is None:
            tr = dict(tr)
            tr["_box"] = b
            out.append(tr)
        else:
            hit["pts"] = sorted(hit["pts"] + tr["pts"])
    return out


def detect_palette_factory(frames, good, k=8):
    """Same blobs as v0 but ONE colour palette for the whole clip (k-means fitted once), so a block keeps its
    colour and outline from frame to frame and tracks survive."""
    sample = np.concatenate([frames[i].reshape(-1, 3)[::7] for i in range(len(frames)) if good[i]][:40]).astype(np.float32)
    _, _, cen = cv2.kmeans(sample, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 3,
                           cv2.KMEANS_PP_CENTERS)
    cen = cen.astype(np.float32)

    def detect(img):
        px = img.reshape(-1, 3).astype(np.float32)
        lab = ((px[:, None, :] - cen[None]) ** 2).sum(2).argmin(1).reshape(img.shape[:2])
        bg = np.bincount(lab.ravel(), minlength=k).argmax()
        out = []
        for c in range(k):
            if c == bg:
                continue
            m = (lab == c).astype(np.uint8)
            m[footage.HUD] = 0
            n, cc, st, _ = cv2.connectedComponentsWithStats(m)
            b_, g_, r_ = cen[c].astype(int)
            for i in range(1, n):
                x, y, w, h, a = st[i]
                if a < transcribe.MIN:
                    continue
                out.append(dict(kind="box", x=float(x), y=float(y), w=float(w), h=float(h),
                                fill=f"#{r_:02X}{g_:02X}{b_:02X}", area=int(a)))
        b_, g_, r_ = cen[bg].astype(int)
        return out, f"#{r_:02X}{g_:02X}{b_:02X}"
    return detect


def _inside(x, y, w, h, cam_xy, margin=12):
    sx, sy = x + cam_xy[0], y + cam_xy[1]
    return sx > margin and sy > 16 + margin and sx + w < W - margin and sy + h < H - margin


_CACHE = {}


def clip_to_vl(path, t0, t1, fps=10.0, detect=None, return_frames=False, palette=True,
               static_fades=True, min_life=None):
    """static_fades=False: scenery never fades (in GD scenery does not pop in view; fades were detector flicker)."""
    key = (path, t0, t1, fps, palette, detect)
    if key not in _CACHE:
        frames, times = read_frames(path, t0, t1, fps)
        good = ~glitch_mask(frames)
        cam, cuts = camera_offsets(frames, good)
        det = detect or (detect_palette_factory(frames, good) if palette else detect_v0)
        dets, bgs = [], []
        for i, f in enumerate(frames):
            d, bg = det(f) if good[i] else ([], None)
            dets.append(d)
            if bg:
                bgs.append(bg)
        _CACHE[key] = (frames, times, good, cam, cuts, dets, bgs)
    frames, times, good, cam, cuts, dets, bgs = _CACHE[key]
    min_life = min_life or MIN_LIFE
    tracks = track(dets, cam)
    for tr in tracks:
        P = np.array(tr["pts"], float)
        c = P[:, 1:3] + P[:, 3:5] / 2
        k = min(3, len(c))
        net = np.hypot(*(np.median(c[-k:], 0) - np.median(c[:k], 0)))
        tr["moving"] = len(P) >= 3 and net > MOVE_NET
    tracks = merge_static(tracks)
    bg = max(set(bgs), key=bgs.count)
    minx, maxx = -cam[:, 0].max() - 50, -cam[:, 0].min() + W + 50
    miny, maxy = -cam[:, 1].max() - 50, -cam[:, 1].min() + H + 50
    out = [f"box bg at ({minx:.0f}, {miny:.0f}) size {maxx - minx:.0f}x{maxy - miny:.0f} fill {bg}"]
    anims = []
    n = 0
    goodidx = [i for i in range(len(frames)) if good[i]]
    tracks.sort(key=lambda tr: -np.median([p[3] * p[4] for p in tr["pts"]]))
    for tr in tracks:
        if len(tr["pts"]) < min_life:
            continue
        P = np.array(tr["pts"], float)
        name = f"o{n}"
        n += 1
        spread = np.hypot(P[:, 1] - np.median(P[:, 1]), P[:, 2] - np.median(P[:, 2])).max()
        w, h = np.median(P[:, 3]), np.median(P[:, 4])
        first, last = int(P[0, 0]), int(P[-1, 0])
        static = not tr.get("moving")
        x0, y0 = (np.median(P[:, 1]), np.median(P[:, 2])) if static else (P[0, 1], P[0, 2])
        x1, y1 = (x0, y0) if static else (P[-1, 1], P[-1, 2])
        # fade only when the object appears / vanishes IN VIEW (scrolling in or out needs no words)
        prev_good = [g for g in goodidx if g < first]
        next_good = [g for g in goodidx if g > last]
        late = bool(prev_good) and _inside(x0, y0, w, h, cam[prev_good[-1]])
        early = bool(next_good) and _inside(x1, y1, w, h, cam[next_good[0]])
        if static and not static_fades:
            late = early = False
        out.append(f"box {name} at ({x0:.0f}, {y0:.0f}) size {w:.0f}x{h:.0f} fill {tr['fill']}" + (" opacity 0" if late else ""))
        if not static:
            rows = np.c_[[times[int(i)] for i in P[:, 0]], P[:, 1], P[:, 2]]
            keep = dp(rows, SIMP)
            steps = [f"move to ({rows[b, 1]:.0f}, {rows[b, 2]:.0f}) {rows[b, 0] - rows[a, 0]:.2f}s"
                     for a, b in zip(keep[:-1], keep[1:])]
            anims.append(f"anim {name} at {rows[0, 0]:.2f}s linear {{ " + " then ".join(steps) + " }")
        if late:
            anims.append(f"anim {name} at {times[first] - 0.01:.2f}s {{ fade in 0.01s }}")
        if early:
            anims.append(f"anim {name} at {times[last] + 0.05:.2f}s {{ fade out 0.01s }}")
    prog = "\n".join(out + camera_lines(cam, times, good, cuts) + anims)
    if return_frames:
        return prog, frames, times, good
    return prog


def evaluate_clip(key, start, dur=10.0, fps=10.0, **kw):
    import evaluate
    path = footage.CLIPS[key][0]
    prog, frames, times, good = clip_to_vl(path, start, start + dur, fps, return_frames=True, **kw)
    gi = [i for i in range(len(frames)) if good[i]]
    s = evaluate.score([frames[i] for i in gi], prog, times=[times[i] for i in gi])
    s["words_s"] = len(prog.split()) / dur
    s["good"] = len(gi)
    return s, prog, frames, times, good


if __name__ == "__main__":
    import evaluate
    for key, start in (("1120", 6.0), ("1113", 7.0)):
        s, prog, frames, times, good = evaluate_clip(key, start)
        gf = [frames[i] for i in range(len(frames)) if good[i]]
        base = evaluate.score(gf, ["\n".join(transcribe.frame_to_vl(f)) for f in gf])
        print(f"{key}: tracked fg_iou {s['fg_iou']:.3f} fg_err {s['fg_err']:.1f} words/s {s['words_s']:.0f} "
              f"(good frames {s['good']})  |  v0 per-frame on same frames fg_iou {base['fg_iou']:.3f} "
              f"fg_err {base['fg_err']:.1f} words/s {base['words'] * 10:.0f}", flush=True)
        open(f"B_prog_{key}.vl", "w").write(prog)
