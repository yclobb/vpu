"""Held-out tracker check (frozen versions, no tuning): start at the first hand-marked player point, count later
marks within 25 px. Clips: 1206 (40-62 s), slaughter (0-76 s). Frames streamed (RAM)."""
import sys, json, time, numpy as np, cv2
sys.path.insert(0, '../attention'); import footage, track as TR, fuse as FU, multilock as ML
G = 'C:/Users/liu98/AppData/Local/Temp/claude/s/465715705052/scratchpad/gt_player/'
gt, times = json.load(open(G + 'gt.json')), json.load(open(G + 'times.json'))

class Lazy:                              # sequential frame access without holding the clip in RAM
    def __init__(s, path, t0, t1, fps):
        s.cap = cv2.VideoCapture(path); s.vf = s.cap.get(5); s.t0, s.fps = t0, fps
        s.n = int((t1 - t0) * fps); s.k = -1; s.f = None
    def __len__(s): return s.n
    def __getitem__(s, i):
        if i != s.k:
            want = round((s.t0 + i / s.fps) * s.vf); cur = int(s.cap.get(1))
            if want < cur or want - cur > 5: s.cap.set(1, want); cur = want
            for _ in range(want - cur): s.cap.grab()          # in-order reading: skip frames, no seek
            ok, f = s.cap.read()
            s.f = cv2.resize(f, (TR.W, TR.H), interpolation=cv2.INTER_AREA); s.k = i
        return s.f

def run(name, t1):
    path = footage.CLIPS[name][0]; g, tt = gt[name], times[name]
    k0 = next(k for k, p in enumerate(g) if p); t0 = tt[k0]; seed = g[k0]
    f10, _ = TR.read_frames(path, t0, t1, 10.0); cam10, _ = TR.camera_offsets(f10, ~TR.glitch_mask(f10)); del f10
    res = {}
    for label, fps in (('fused', 30.0), ('multi', 10.0)):
        fr = Lazy(path, t0, t1, fps); tq = np.arange(len(fr)) / fps
        cam = np.c_[np.interp(tq, np.arange(len(cam10)) / 10, cam10[:, 0]), np.interp(tq, np.arange(len(cam10)) / 10, cam10[:, 1])]
        tm = time.time()
        P = FU.fuse_track(fr, seed, cam)[0] if label == 'fused' else ML.multi_lock(fr, seed, cam)[0]
        ms = (time.time() - tm) / len(fr) * 1000
        hit = tot = 0
        for p, t in zip(g[k0 + 1:], tt[k0 + 1:]):
            if p is None or t >= t1: continue
            i = min(len(P) - 1, int(round((t - t0) * fps))); tot += 1
            hit += np.hypot(P[i][0] - p[0], P[i][1] - p[1]) <= 25
        res[label] = (hit, tot, round(ms, 1))
        print(name, label, f'{hit}/{tot} marks within 25 px', f'{ms:.1f} ms/frame at {fps:.0f} fps', flush=True)
    return res

if __name__ == '__main__':
    run('1206', 62.0); run('slaughter', 76.0)
