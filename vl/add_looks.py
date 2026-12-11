"""Attention looks -> VL. Per frame: surprise = |frame - previous frame moved by the camera| (prediction error, camera
compensated), overlay masked (learned). The strongest surprise regions get a LOOK: a small image patch saved next to
the VL and named in a comment (doc: texture ref = stored patch Claude can look at). General: no game knowledge.
Budget: `per_s` looks per second, each at least `min_gap` px from the others in that slot."""
import os, cv2, numpy as np, overlay as O

def surprise_maps(frames):
    ov = O.overlay_mask(frames)
    g = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32) for f in frames]
    maps = [np.zeros_like(g[0])]
    for a, b in zip(g[:-1], g[1:]):
        (dx, dy), _ = cv2.phaseCorrelate(a, b)
        w = cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (a.shape[1], a.shape[0]), borderMode=cv2.BORDER_REPLICATE)
        d = cv2.GaussianBlur(np.abs(b - w), (9, 9), 0); d[ov] = 0
        m = int(np.ceil(max(abs(dx), abs(dy)))) + 2              # border strip the shift invented
        d[:m] = d[-m:] = 0; d[:, :m] = d[:, -m:] = 0
        maps.append(d)
    # changing overlay text (counters) is not static, so overlay_mask misses it. It IS: surprising in most frames
    # at the same screen spot, next to the static overlay. Mask that too (the subject is persistent but not next
    # to the overlay, so it survives).
    persist = np.mean([m > 12 for m in maps[1:]], axis=0) > 0.3
    near = cv2.dilate(ov.astype(np.uint8), np.ones((81, 81), np.uint8)) > 0
    lab_n, lab = cv2.connectedComponents((persist & near).astype(np.uint8))
    extra = cv2.dilate((persist & near).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    for m in maps: m[extra] = 0
    return maps

def add_looks(prog, frames, times, outdir, stem, per_s=2.0, size=48, min_gap=60):
    maps = surprise_maps(frames); H, W = maps[0].shape; half = size // 2
    out = ["# looks: where the camera motion did not explain the change (strongest first); patch = what was there"]
    slot = 1.0 / per_s; i = 0
    while i < len(frames):
        j = i
        while j < len(frames) and times[j] - times[i] < slot: j += 1
        k = max(range(i, j), key=lambda q: maps[q].max())        # most surprising frame in this slot
        d = maps[k].copy(); picked = []
        for _ in range(2):
            y, x = np.unravel_index(np.argmax(d), d.shape)
            if d[y, x] < 12: break                               # nothing surprising
            picked.append((x, y, float(d[y, x])))
            d[max(0, y - min_gap):y + min_gap, max(0, x - min_gap):x + min_gap] = 0
        for n, (x, y, s) in enumerate(picked):
            x0, y0 = int(np.clip(x - half, 0, W - size)), int(np.clip(y - half, 0, H - size))
            fn = f"{stem}_look_{times[k]:05.2f}_{n}.png"
            cv2.imwrite(os.path.join(outdir, fn), cv2.resize(frames[k][y0:y0 + size, x0:x0 + size], (size * 2, size * 2), interpolation=cv2.INTER_NEAREST))
            out.append(f"# look {times[k]:.2f}s screen ({x0}, {y0}) {size}x{size} surprise {s:.0f}: {fn}")
        i = j
    return prog + "\n" + "\n".join(out)


def add_follow(prog, frames, times, outdir, stem, every=0.5, size=48):
    """What the camera follows: a spot that keeps changing at about the same SCREEN place while the world scrolls
    (persistent surprise away from the overlay). Every `every` s, a patch at the strongest surprise inside that zone."""
    maps = surprise_maps(frames); H, W = maps[0].shape; half = size // 2
    ov = O.overlay_mask(frames)
    far = cv2.dilate(ov.astype(np.uint8), np.ones((81, 81), np.uint8)) == 0
    hist = np.zeros((H, W), np.float32)                       # where each frame's top-3 surprise peaks land
    for m in maps[1:]:
        d = m * far
        for _ in range(3):
            y, x = np.unravel_index(np.argmax(d), d.shape)
            if d[y, x] < 12: break
            blob = np.zeros((H, W), np.float32); cv2.circle(blob, (int(x), int(y)), 20, 1.0, -1); hist += blob
            d[max(0, y - 40):y + 40, max(0, x - 40):x + 40] = 0
    persist = hist / max(len(maps) - 1, 1)
    zone = persist > 0.5 * persist.max()
    n, lab, st, _ = cv2.connectedComponentsWithStats(zone.astype(np.uint8))
    if n > 1:                                                  # keep the most visited connected zone only
        best = 1 + int(np.argmax([persist[lab == i].sum() for i in range(1, n)]))
        zone = lab == best
    if not zone.any(): return prog
    ys, xs = np.nonzero(zone)
    out = [f"# follow: the camera keeps this screen zone (x {xs.min()}-{xs.max()}, y {ys.min()}-{ys.max()}) on something "
           f"that changes in {persist.max():.0%} of frames = likely the subject; patch = what is there"]
    last = -1e9
    for k, t in enumerate(times):
        if t - last < every: continue
        last = t
        d = maps[k] * zone
        if d.max() < 12: out.append(f"# follow {t:.2f}s: nothing changing"); continue
        y, x = np.unravel_index(np.argmax(d), d.shape)
        x0, y0 = int(np.clip(x - half, 0, W - size)), int(np.clip(y - half, 0, H - size))
        fn = f"{stem}_follow_{t:05.2f}.png"
        cv2.imwrite(os.path.join(outdir, fn), cv2.resize(frames[k][y0:y0 + size, x0:x0 + size], (size * 2, size * 2), interpolation=cv2.INTER_NEAREST))
        out.append(f"# follow {t:.2f}s screen ({x0}, {y0}): {fn}")
    return prog + "\n" + "\n".join(out)
