"""Real-footage test bed for the attention searcher (stand-in perception until M1-M2 exist).

Pieces = a fixed grid of cells over the 480x300 frame (24x15 cells of 20 px); regions = 3x3 cells.
Camera = global shift from phase correlation (GD scrolls), removed before differencing.
Event (ground truth) = a cell whose FULL-res camera-compensated change exceeds a threshold
                       (something moved or appeared that the scroll does not explain).
Hint (periphery)    = the same change measured on a 1/8-size frame, averaged per region.
HUD corners are masked (counters change every frame). Blank/black glitch frames are skipped.
"""
from __future__ import annotations

import sys

import cv2
import numpy as np

W, H, CELL = 480, 300, 20
GX, GY = W // CELL, H // CELL          # 24 x 15 cells
RX, RY = GX // 3, GY // 3              # 8 x 5 regions
CLIPS = {
    "1113": ("C:/Users/liu98/Videos/Captures/Geometry Dash 2026-11-13 19-35-16.mp4", 7.0, 47.0),
    "1120": ("C:/Users/liu98/Videos/Captures/Geometry Dash 2026-11-20 19-45-27.mp4", 6.0, 28.0),
    "1125": ("C:/Users/liu98/Videos/Captures/Geometry Dash 2026-11-25 22-12-39.mp4", 7.0, 29.0),
    "1206": ("C:/Users/liu98/Videos/Captures/Geometry Dash 2026-12-06 15-02-06.mp4", 8.0, 81.0),
    "slaughter": ("C:/Users/liu98/Documents/vpu/footage/slaughterhouse/slaughter_full.mp4", 0.0, 82.0),   # YouTube capture, quiz only
    "supertux": ("C:/Users/liu98/Documents/vpu/footage/supertux/supertux_l1.mp4", 0.0, 36.8),   # Wikimedia Commons, GPL; non-GD generality test
    "supertux8": ("C:/Users/liu98/Documents/vpu/footage/supertux8/st8.mp4", 0.0, 475.4),   # Commons GPL, 8-min long-video test
    "xonotic": ("C:/Users/liu98/Documents/vpu/footage/xonotic/xonotic.mp4", 1.0, 28.0),   # DEV (B1): Commons GPLv3, first 5 MB of 480p transcode; FPS
    "dev1113": ("C:/Users/liu98/Videos/Captures/Geometry Dash 2026-11-13 19-35-16.mp4", 24.0, 46.0),   # DEV (B1): GD, after prune-training grabs (8.5-20.4 s)
    "0724": ("C:/Users/liu98/Downloads/2026-07-24_12-14-29.mp4", 2.0, 138.0),   # other level, final test only
}
HUD = np.zeros((H, W), bool)
HUD[:66, :135] = True                  # attempt / fps / cps text (checked on overlays)
HUD[:16, :] = True                     # progress bar + % along the top edge


def comp_diff(prev, cur):
    """|cur - prev shifted by the global camera motion|, HUD masked."""
    (dx, dy), _ = cv2.phaseCorrelate(prev.astype(np.float32), cur.astype(np.float32))
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    warped = cv2.warpAffine(prev, M, (prev.shape[1], prev.shape[0]), borderMode=cv2.BORDER_REPLICATE)
    d = cv2.absdiff(cur, warped).astype(np.float32)
    return d, (dx, dy)


def extract(key: str, fps_out: float = 10.0):
    path, t0, t1 = CLIPS[key]
    cap = cv2.VideoCapture(path)
    vfps = cap.get(5)
    ev_maps, hints, raw, kept, cellhint, shifts = [], [], [], [], [], []
    prev = prev_s = None
    t = t0
    while t < t1:
        cap.set(1, round(t * vfps))
        ok, f = cap.read()
        t += 1.0 / fps_out
        if not ok:
            break
        g = cv2.cvtColor(cv2.resize(f, (W, H), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        if g.std() < 8:                  # blank / black capture glitch
            prev = None
            continue
        small = cv2.resize(g, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
        if prev is not None:
            d, sh = comp_diff(prev, g)
            d[HUD] = 0
            cell = d.reshape(GY, CELL, GX, CELL).mean((1, 3))           # full-res change per cell
            ds, _ = comp_diff(prev_s, small)
            hud_s = cv2.resize(HUD.astype(np.uint8), (W // 8, H // 8), interpolation=cv2.INTER_NEAREST).astype(bool)
            ds[hud_s] = 0
            up = cv2.resize(ds, (W, H), interpolation=cv2.INTER_LINEAR)
            reg = up.reshape(RY, H // RY, RX, W // RX).mean((1, 3))     # blurry change per region
            raw.append(cell)
            cellhint.append(up.reshape(GY, CELL, GX, CELL).mean((1, 3)))   # blurry change per cell
            shifts.append(sh)
            hints.append(reg)
            kept.append(t - 1.0 / fps_out)
        prev, prev_s = g, small
    raw = np.array(raw)
    hints = np.array(hints)
    return raw, hints, np.array(kept), np.array(cellhint), np.array(shifts)


def main():
    out = {}
    for key in (sys.argv[1:] or CLIPS):
        raw, hints, ts, ch, sh = extract(key)
        np.savez_compressed(f"footage_{key}.npz", cell=raw, hint=hints, t=ts, cellhint=ch, shift=sh)
        print(key, raw.shape, hints.shape, f"cell change p50 {np.median(raw):.2f} p90 {np.percentile(raw, 90):.2f}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
