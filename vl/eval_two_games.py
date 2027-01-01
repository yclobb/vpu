"""Ablation on TWO games at once (GD 1120 + SuperTux L1, both development clips). A change counts only if it helps both.
'parked' = a box that never moves: a control that exposes scores the footage gives away for free."""
import sys, json, pickle, numpy as np, cv2
sys.path.insert(0, '../attention'); import footage, track as TR, fuse as FU
from eval_trackers import Lazy, G
S = 'C:/Users/liu98/AppData/Local/Temp/claude/s/465715705052/scratchpad/'
def clips():
    g = pickle.load(open('carlos_gt_1120.pkl', 'rb'))
    m = [(6 + k / 10, (b[0] + b[2] / 2, b[1] + b[3] / 2)) for k, b in enumerate(g) if b and b[2] >= 12 and b[3] >= 12 and 16 < b[0] < 450]
    yield 'gd1120', footage.CLIPS['1120'][0], 28.0, m
    d = json.load(open(G + 'gt_supertux.json')); m = [(t, tuple(p)) for t, p in zip(d['times'], d['supertux']) if p]
    yield 'supertux', footage.CLIPS['supertux'][0], m[-1][0] + .3, m
out = {}
for name, path, t1, m in clips():
    t0, seed = m[0]
    f10, _ = TR.read_frames(path, t0, t1, 10.0); c, _ = TR.camera_offsets(f10, ~TR.glitch_mask(f10))
    im = f10[0].copy(); x, y = map(int, seed); cv2.rectangle(im, (x - 16, y - 16), (x + 16, y + 16), (0, 0, 255), 1); cv2.imwrite(S + f'seed_{name}.png', im); del f10
    n = int((t1 - t0) * 30); tq = np.arange(n) / 30; cam = np.c_[[np.interp(tq, np.arange(len(c)) / 10, c[:, k]) for k in (0, 1)]].T
    runs = {'parked': (np.tile(seed, (n, 1)), [])}
    for lab, kw in (('base', {}), ('+bg rule', dict(self_bg=True)), ('+moving relock', dict(anim_relock=True)), ('+both', dict(self_bg=True, anim_relock=True))):
        runs[lab] = FU.fuse_track(Lazy(path, t0, t1, 30.0), seed, cam, **kw)
    for lab, (P, ev) in runs.items():
        e = [float(np.hypot(*(P[min(n - 1, round((t - t0) * 30))] - np.array(p)))) for t, p in m[1:]]
        lost = next((round(t, 1) for (t, _), q in zip(m[1:], e) if q > 25), None)
        print(f'{name:9s}{lab:16s}{sum(q <= 25 for q in e)}/{len(e)}  first miss {lost}s (start {t0:.1f})  relocks {len(ev)}  at(0,0) {100*np.mean((P<1).all(1)):.0f}%', flush=True)
    out[name] = dict(t0=t0, marks=m, cam=cam, runs=runs)
pickle.dump(out, open(S + 'two_games.pkl', 'wb'))
