"""Pace line for any video: how fast the camera's view moves, per stretch (phase correlation between frames), split
where the speed changes, worded relative to the video's own median. General: no game words."""
import cv2, numpy as np

_ORB = cv2.ORB_create(600); _BF = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)

def _orb_speed(a, b, dt):
    k1, d1 = _ORB.detectAndCompute(a.astype(np.uint8), None); k2, d2 = _ORB.detectAndCompute(b.astype(np.uint8), None)
    if d1 is None or d2 is None: return np.nan
    m = _BF.match(d1, d2)
    if len(m) < 12: return np.nan
    d = np.array([[k2[x.trainIdx].pt[0] - k1[x.queryIdx].pt[0], k2[x.trainIdx].pt[1] - k1[x.queryIdx].pt[1]] for x in m])
    return float(np.hypot(*np.median(d, 0))) / dt

def speeds(frames, times):
    out, prev = [], None
    for f, t in zip(frames, times):
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)[16:].astype(np.float32)
        if prev is not None and np.abs(g - prev[1]).mean() < 0.5: continue      # duplicate frame (capture stall): no information
        if prev is not None and g.std() > 4 and prev[1].std() > 4:
            (dx, dy), r = cv2.phaseCorrelate(prev[1], g)
            dt = max(t - prev[0], 1e-3); vp = np.hypot(dx, dy) / dt if r > 0.15 else np.nan
            vo = _orb_speed(prev[1], g, dt)
            # trust a speed only when two independent estimators agree (both near still, or within a factor of 2)
            ok = np.isfinite(vp) and np.isfinite(vo) and (max(vp, vo) < 15 or max(vp, vo) / max(min(vp, vo), 1e-3) < 2)
            out.append((t, (vp + vo) / 2 if ok else np.nan))
        else: out.append((t, np.nan))
        prev = (t, g)
    return out

def add_pace(prog, frames, times, min_len=1.5):
    sp = speeds(frames, times)
    import sys; print(f"pace: {len(frames)} frames, times {min(times) if len(times) else None}-{max(times) if len(times) else None}, "
                      f"{len(sp)} speeds, {sum(np.isfinite(v) for _, v in sp)} finite, frame shape {frames[0].shape if len(frames) else None}", file=sys.stderr)
    if not sp: return prog
    t = np.array([a for a, _ in sp]); v = np.array([b for _, b in sp])
    # 1 s medians, then merge neighbours whose speed is within a factor of 1.8 (or both near still)
    secs = np.arange(np.floor(t.min()), np.ceil(t.max()))
    med = [np.nanmedian(v[(t >= s) & (t < s + 1)]) if np.isfinite(v[(t >= s) & (t < s + 1)]).any() else np.nan for s in secs]
    segs = []
    for s, m in zip(secs, med):
        if not np.isfinite(m): m = np.nan
        if not np.isfinite(m):
            if segs and not np.isfinite(segs[-1][2][-1]): segs[-1][1] = s + 1
            else: segs.append([s, s + 1, [np.nan]])
            continue
        if segs and np.isfinite(np.median(segs[-1][2])) and ((max(m, 15) / max(np.median(segs[-1][2]), 15)) < 1.8 and (max(np.median(segs[-1][2]), 15) / max(m, 15)) < 1.8):
            segs[-1][1] = s + 1; segs[-1][2].append(m)
        else: segs.append([s, s + 1, [m]])
    # absorb stretches shorter than min_len into the neighbour before
    merged = []
    for a, b, ms in segs:
        if merged and b - a < min_len: merged[-1][1] = b; merged[-1][2] += ms
        else: merged.append([a, b, ms])
    if not merged: return prog + "\n# pace: unclear (no measurable view motion)\n"
    allm = np.nanmedian(np.concatenate([np.array(m, float) for *_, m in merged]))
    def word(x):
        if x < 15: return "camera nearly still"
        r = x / max(allm, 1e-6)
        return "very fast" if r > 2 else "fast" if r > 1.3 else "slow" if r < 0.5 else "medium"
    lines = ["# pace (how fast the view scrolls; relative to this video's median %.0f px/s):" % allm]
    for a, b, ms in merged:
        ok = [m for m in ms if np.isfinite(m)]
        if len(ok) < 0.5 * len(ms): lines.append(f"# pace {a:.0f}-{b:.0f}s: unclear (dark, blank or no matchable detail)"); continue
        x = float(np.median(ok)); lines.append(f"# pace {a:.0f}-{b:.0f}s: {word(x)} (~{x:.0f} px/s)")
    return prog + "\n" + "\n".join(lines) + "\n"
