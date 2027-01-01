"""VPU6, step 1: is a close-up worth it, and can a search find the good ones without opening them all?

Every STEP s the screen is split into GX x GY cells. A look opens one cell at full size.
  hint    what the blurry 160x90 view can tell: share of the cell that is new (see.py's law)
  reward  what a look really shows: share of the cell that is new AND lost in the 240x135 picture the reader gets
          (new = colour outside everything nearby STEP s ago, motion undone, at full size)
  python looks.py            compute tables for test22 + test23 -> tables/*.npz
"""
import glob, os, sys, time
import cv2
import numpy as np

STEP, GX, GY = .5, 8, 5
W, H = 840, 470                 # full-size working picture (clips are 854x480 or 1280x720)
CW, CH = W // GX, H // GY
LOST = NEW = 40                 # same colour threshold as see.py
SMALL, TILE = (160, 90), (240, 135)
HERE = os.path.dirname(os.path.abspath(__file__))
FOOT = os.path.join(HERE, '..', 'footage')


def clips():
    out = {f'22-{i:02d}': f'{FOOT}/test22/rec/test22-{i:02d}.mp4' for i in range(1, 16)}
    out.update({f'23-{i:02d}': f'{FOOT}/test23/c{i:02d}/clip.mp4' for i in range(1, 9)})
    return out


def unlike(now, before, flow, reach):
    """distance of each pixel's colour outside the colours near it before, motion undone"""
    h, w = now.shape[:2]
    gy, gx = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = gx + flow[..., 0], gy + flow[..., 1]
    moved = cv2.remap(before, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    k = np.ones((2 * reach + 1,) * 2, np.uint8)
    d = cv2.max(cv2.subtract(now, cv2.dilate(moved, k)), cv2.subtract(cv2.erode(moved, k), now)).max(2)
    d[(x < 0) | (y < 0) | (x > w - 1) | (y > h - 1)] = 0
    return d


def per_cell(mask):
    return cv2.resize(mask.astype(np.float32), (GX, GY), interpolation=cv2.INTER_AREA).ravel()


def table(path):
    cap = cv2.VideoCapture(path); fps = cap.get(5); n = int(cap.get(7)); every = max(1, round(STEP * fps))
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    T, hint, reward, lost_all, prev = [], [], [], [], None
    for i in range(n):
        if not cap.grab(): break
        if i % every: continue
        full = cv2.resize(cap.retrieve()[1], (W, H), interpolation=cv2.INTER_AREA)
        small = cv2.resize(full, SMALL, interpolation=cv2.INTER_AREA)
        tile = cv2.resize(cv2.resize(full, TILE, interpolation=cv2.INTER_AREA), (W, H), interpolation=cv2.INTER_CUBIC)
        lost = cv2.absdiff(full, tile).max(2) > LOST
        if prev is not None:
            flow = dis.calc(cv2.cvtColor(small, 6), cv2.cvtColor(prev[1], 6), None)
            big = cv2.resize(flow, (W, H)) * np.float32([W / SMALL[0], H / SMALL[1]])
            T.append(i / fps)
            hint.append(per_cell(unlike(small, prev[1], flow, 2) > NEW))
            reward.append(per_cell((unlike(full, prev[0], big, 6) > NEW) & lost))
            lost_all.append(per_cell(lost))
        prev = (full, small)
    return np.array(T), np.array(hint), np.array(reward), np.array(lost_all)


if __name__ == '__main__':
    os.makedirs(f'{HERE}/tables', exist_ok=True)
    for name, path in clips().items():
        t0 = time.time(); T, h, r, l = table(path)
        np.savez(f'{HERE}/tables/{name}.npz', T=T, hint=h, reward=r, lost=l)
        c = np.corrcoef(h.ravel(), r.ravel())[0, 1]
        print(f'{name} {len(T)} steps, {time.time()-t0:.0f} s, hint-reward corr {c:.2f}, cells with reward>2%: {(r>.02).mean():.1%}', flush=True)
