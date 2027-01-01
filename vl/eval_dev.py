"""DEV check (clip 1120, eye-checked pseudo GT, 6-28 s @10 fps boxes): develop here, never on the held-out clips."""
import sys, pickle, numpy as np, cv2
sys.path.insert(0, '../attention'); import footage, track as TR, fuse as FU, multilock as ML
from eval_trackers import Lazy
def dev(label, **kw):
    path, t0, t1 = footage.CLIPS['1120'][0], 6.0, 28.0
    g = pickle.load(open('carlos_gt_1120.pkl', 'rb')); k0 = next(k for k, b in enumerate(g) if b and b[2] >= 12 and b[3] >= 12 and 16 < b[0] < 450)   # a real player box, not an edge sliver
    s0 = t0 + k0 / 10; b = g[k0]; seed = (b[0] + b[2] / 2, b[1] + b[3] / 2)
    f10, _ = TR.read_frames(path, s0, t1, 10.0); cam10, _ = TR.camera_offsets(f10, ~TR.glitch_mask(f10)); del f10
    fps = 30.0 if label.startswith('fused') else 10.0
    fr = Lazy(path, s0, t1, fps); tq = np.arange(len(fr)) / fps
    cam = np.c_[np.interp(tq, np.arange(len(cam10)) / 10, cam10[:, 0]), np.interp(tq, np.arange(len(cam10)) / 10, cam10[:, 1])]
    P = FU.fuse_track(fr, seed, cam, **kw)[0] if label.startswith('fused') else ML.multi_lock(fr, seed, cam)[0]
    hit = tot = 0
    for k in range(k0 + 1, len(g)):
        if g[k] is None: continue
        i = min(len(P) - 1, int(round((k - k0) / 10 * fps))); x, y, w, h = g[k]; tot += 1
        hit += np.hypot(P[i][0] - x - w / 2, P[i][1] - y - h / 2) <= 25
    print('DEV 1120', label, f'{hit}/{tot}', flush=True)
if __name__ == '__main__':
    dev('multi'); dev('fused-static', dyn=False); dev('fused-dynamic', dyn=True)
