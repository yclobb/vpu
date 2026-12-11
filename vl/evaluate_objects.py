"""Objects-only score (instance A; evaluate.py untouched). Object mask = dark solids (V<100) | saturated pixels off
the background hue (items) | white (text, glow). Background panels and grid lines are excluded, so drawing scenery
earns nothing here. A block's lower body (gradient towards the bg colour) only counts where it is still dark."""
import cv2, numpy as np
import vl
from evaluate import HUD

def obj_mask(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV); h = hsv[..., 0].astype(int); md = int(np.median(h))
    hd = np.minimum(np.abs(h - md), 180 - np.abs(h - md))
    q = (img // 16).reshape(-1, 3); vals, cnt = np.unique(q, axis=0, return_counts=True)
    bgc = vals[cnt.argmax()] * 16 + 8
    far = np.abs(img.astype(int) - bgc).max(2) > 40                  # dark themes: the dark bg is not an object
    m = ((hsv[..., 2] < 100) & far) | ((hsv[..., 1] > 90) & (hd > 12) & (hsv[..., 2] > 100)) \
        | ((hsv[..., 1] < 70) & (hsv[..., 2] > 200))
    m[HUD] = False
    return m

def score_objects(frames, codes, size=(480, 300)):
    ious, missed, extra = [], [], []
    for f, code in zip(frames, codes):
        r = np.array(vl.render(vl.parse(code), size).convert("RGB"))[:, :, ::-1]
        a, b = obj_mask(f), obj_mask(r)
        ious.append(vl.iou(a, b)); n = max(1, a.sum())
        missed.append((a & ~b).sum() / n); extra.append((b & ~a).sum() / n)
    return dict(obj_iou=float(np.mean(ious)), obj_missed=float(np.mean(missed)), obj_extra=float(np.mean(extra)))
