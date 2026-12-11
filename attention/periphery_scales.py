"""How blurry can the periphery be? Per-cell camera-compensated change measured on frames downscaled by
4, 8 (current) and 16, saved as footage_<key>_s<f>.npz (cellhint only; frames aligned with footage_<key>.npz)."""
import sys

import cv2
import numpy as np

from footage import CELL, CLIPS, GX, GY, H, HUD, W, comp_diff


def extract(key, factors=(4, 16), fps_out=10.0):
    path, t0, t1 = CLIPS[key]
    cap = cv2.VideoCapture(path)
    vfps = cap.get(5)
    out = {f: [] for f in factors}
    prev = {f: None for f in factors}
    t = t0
    while t < t1:
        cap.set(1, round(t * vfps))
        ok, fr = cap.read()
        t += 1.0 / fps_out
        if not ok:
            break
        g = cv2.cvtColor(cv2.resize(fr, (W, H), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        if g.std() < 8:                         # same skip rule as footage.py, so frames stay aligned
            prev = {f: None for f in factors}
            continue
        for f in factors:
            small = cv2.resize(g, (W // f, H // f), interpolation=cv2.INTER_AREA)
            if prev[f] is not None:
                ds, _ = comp_diff(prev[f], small)
                hud = cv2.resize(HUD.astype(np.uint8), (W // f, H // f), interpolation=cv2.INTER_NEAREST).astype(bool)
                ds[hud] = 0
                up = cv2.resize(ds, (W, H), interpolation=cv2.INTER_LINEAR)
                out[f].append(up.reshape(GY, CELL, GX, CELL).mean((1, 3)))
            prev[f] = small
    for f in factors:
        np.savez_compressed(f"footage_{key}_s{f}.npz", cellhint=np.array(out[f]))
    ref = len(np.load(f"footage_{key}.npz")["cell"])
    print(key, {f: len(out[f]) for f in factors}, "aligned with", ref, flush=True)


if __name__ == "__main__":
    for k in (sys.argv[1:] or CLIPS):
        extract(k)
