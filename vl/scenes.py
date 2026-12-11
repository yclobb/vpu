"""Streaming scene markers (Lucas 12-11): "!scene change" when the picture jumps to something new, and
"!scene return [x ms from change]" when it comes back to a scene seen before (x = time since the change that left it).
Cheap enough for live video: one 32x18 thumbnail + colour histogram per sampled frame, no detector.
Usage: python scenes.py CLIPKEY [FPS]"""
import sys, cv2, numpy as np
sys.path.insert(0, "../attention"); import footage

def sig(f):
    small = cv2.resize(f, (32, 18), interpolation=cv2.INTER_AREA).astype(np.float32)
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    h = cv2.calcHist([hsv], [0, 1, 2], None, [8, 4, 4], [0, 180, 0, 256, 0, 256]).ravel(); h /= h.sum() + 1e-9
    return small, h

def dist(a, b):        # layout difference (0..1) + colour-mix difference (0..1)
    return np.abs(a[0] - b[0]).mean() / 255 + 0.5 * np.abs(a[1] - b[1]).sum()

def markers(frames_iter, fps, jump=3.0, floor=0.12, same=0.6, window=3.0, settle=0.5):
    """Lucas 12-11: '!scene change' the moment the picture jumps; '!scene return [x ms from change]' only when it then
    comes back to the scene from JUST BEFORE that change (impact frame, flash, quick cut-away), x = how long it was away.
    A change that doesn't come back within `window` s simply stands. Jumps while the picture hasn't settled for `settle` s
    belong to the same change (fades / wipes = one change)."""
    out, prev, diffs, pre, t_change, last_jump = [], None, [], None, None, -9
    for i, f in frames_iter:
        t = i / fps; s = sig(f)
        if prev is None: out.append((t, "!scene start")); prev = s; continue
        d = dist(s, prev); diffs.append(d); base = np.median(diffs[-int(5 * fps):]) if len(diffs) > 5 else d
        if pre is not None:                                            # a change is open: did we come back?
            back = dist(s, pre[1])
            if back < max(same * dist(pre[2], pre[1]), floor / 2):      # much closer to the pre-change picture than the jump was
                out.append((t, f"!scene return [{(t - t_change) * 1000:.0f} ms from change]")); pre = None
                last_jump = t; prev = s; continue                        # the jump back is part of the return, not a new change
            elif t - t_change > window: pre = None                       # it stayed changed: a real scene change
        if d > max(floor, jump * base):
            if t - last_jump >= settle and pre is None:                  # a fresh jump on a settled picture = a new change
                out.append((t, "!scene change")); t_change = t; pre = (t, prev, s)
            last_jump = t
        prev = s
    return out

def stream(path, fps):
    c = cv2.VideoCapture(path); src = c.get(cv2.CAP_PROP_FPS) or 30; step = max(1, round(src / fps)); i = 0
    while True:
        ok, f = c.read()
        if not ok: break
        if i % step == 0: yield i // step, f
        i += 1

if __name__ == "__main__":
    import time
    key = sys.argv[1]; fps = float(sys.argv[2]) if len(sys.argv) > 2 else 5; t0 = time.time()
    m = markers(stream(footage.CLIPS[key][0], fps), fps)
    for t, s in m: print(f"{t:7.1f}s  {s}")
    print(f"# {len(m)} markers; processed in {time.time() - t0:.1f}s of wall time", file=sys.stderr)
