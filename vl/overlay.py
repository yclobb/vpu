"""Learn the screen overlay (HUD, watermark, counters) from the clip itself: pixels with structure that stay put
on SCREEN while the camera moves. General: no coordinates. overlay_mask(frames) -> bool (H, W)."""
import cv2, numpy as np
def overlay_mask(frames, min_shift=4.0, frac=0.6):
    g = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32) for f in frames]
    edges = [cv2.Canny(f, 80, 160) > 0 for f in frames]
    hits = np.zeros(g[0].shape); n = 0
    for a, b, ea, eb in zip(g[:-1], g[1:], edges[:-1], edges[1:]):
        (dx, dy), _ = cv2.phaseCorrelate(a, b)
        if np.hypot(dx, dy) < min_shift: continue           # camera still: everything looks static, uninformative
        hits += (ea & eb & (np.abs(a - b) < 20)); n += 1    # an edge that did NOT move with the camera
    if n == 0: return np.zeros(g[0].shape, bool)
    m = (hits / n) > frac
    return cv2.dilate(m.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
