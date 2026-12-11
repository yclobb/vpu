"""Screen overlay (learned by overlay.py) -> VL `text` regions + image patches (doc: texture ref = a stored patch
Claude can look at). One snapshot per region per `every` seconds, saved next to the VL; listed in comments."""
import os, cv2, numpy as np, overlay as O
def add_overlay(prog, frames, times, outdir, stem, every=1.0):
    m = O.overlay_mask(frames)
    # whole text blocks, not fragments: close gaps between overlay pieces so a value keeps its neighbours/labels
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 41), np.uint8)) > 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    regs = [tuple(st[i][:4]) for i in range(1, n) if st[i][4] >= 60]
    if not regs: return prog
    out = ["# screen overlay (fixed on screen, not part of the world): text regions with image snapshots"]
    last = -1e9
    for k, (x, y, w, h) in enumerate(regs):
        out.append(f"text overlay{k} at ({x}, {y}) size {w}x{h} conf 0.5    # screen-fixed")
    for f, t in zip(frames, times):
        if t - last < every: continue
        last = t
        for k, (x, y, w, h) in enumerate(regs):
            fn = f"{stem}_ov{k}_{t:05.1f}.png"
            cv2.imwrite(os.path.join(outdir, fn), cv2.resize(f[y:y + h, x:x + w], (w * 2, h * 2), interpolation=cv2.INTER_NEAREST))
            out.append(f"# patch overlay{k} at {t:.1f}s: {fn}")
    return prog + "\n" + "\n".join(out)
