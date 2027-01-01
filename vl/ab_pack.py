"""End-to-end test packs: p = the loop's own looks + its timeline; q = evenly spaced frames, same tokens."""
import sys, os, cv2, numpy as np, lookloop as LL
from eval_trackers import Lazy
S = sys.argv[1]; F = '../footage/'
def sheets(path, ts, out):
    os.makedirs(out, exist_ok=True); T = []
    for t in ts:
        im = Lazy(path, t, t + .2, 30.)[0].copy(); cv2.putText(im, f'{t:.1f}s', (8, 24), 0, .6, (0, 0, 0), 4); cv2.putText(im, f'{t:.1f}s', (8, 24), 0, .6, (0, 255, 255), 1); T.append(im)
    for s in range(0, len(T), 6):
        g = T[s:s + 6]
        while len(g) % 3: g.append(np.zeros_like(T[0]))
        cv2.imwrite(f'{out}/sheet_{s // 6}.png', np.vstack([np.hstack(g[r:r + 3]) for r in range(0, len(g), 3)]))
for k, path, t0, t1 in (('st', F + 'supertux/supertux_l1.mp4', .5, 34), ('gta', F + 'gta6/gta6_drive.mp4', 0, 22.5)):
    r = LL.run(path, t0, t1, f'{S}/ll_{k}'); ts = sorted(r['L']); tl = '\n'.join(r['timeline']); extra = round(len(tl) / 3 / LL.tok_img)
    sheets(path, ts, f'{S}/ab/{k}_p'); open(f'{S}/ab/{k}_p/timeline.txt', 'w').write('When each thing is on screen (automatic, can be off by up to ~1 s):\n' + tl + '\n')
    n = len(ts) + max(extra, 1); sheets(path, np.linspace(t0, t1 - .1, n), f'{S}/ab/{k}_q'); print(k, 'loop frames', len(ts), 'timeline tok', len(tl) // 3, 'even frames', n)
sheets(F + 'gta6/gta6_drive.mp4', np.arange(0, 22.5, .5), f'{S}/ab/gta_dense')
