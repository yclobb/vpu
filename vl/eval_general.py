"""Same code and settings on 4 kinds of footage: GD, SuperTux, anime (3 shots), GTA 6. A change counts only if it helps
across them. Hit = tracker centre inside the target's box. 'parked' = a box that never moves (control: what the
footage gives away for free)."""
import sys, json, pickle, numpy as np, cv2
sys.path.insert(0, '../attention'); import footage, track as TR, fuse as FU
from eval_trackers import Lazy, G
S = 'C:/Users/liu98/AppData/Local/Temp/claude/s/465715705052/scratchpad/'; F = 'C:/Users/liu98/Documents/vpu/footage/'
def clips():
    g = pickle.load(open('carlos_gt_1120.pkl', 'rb'))
    yield 'GD', footage.CLIPS['1120'][0], [(6 + k / 10, [int(b[0]), int(b[1]), int(b[0] + b[2]), int(b[1] + b[3])]) for k, b in enumerate(g) if b and b[2] >= 12 and b[3] >= 12 and 16 < b[0] < 450]
    d = json.load(open(G + 'gt_supertux.json'))
    yield 'SuperTux', footage.CLIPS['supertux'][0], [(t, [p[0] - 16, p[1] - 16, p[0] + 16, p[1] + 16]) for t, p in zip(d['times'], d['supertux']) if p]
    a = json.load(open('marks_anime_gta6.json'))
    for k in ('anime_girl', 'anime_dragon', 'anime_face'): yield k, F + 'anime/levia.mp4', [(m['t'], m['box']) for m in a[k]]
    yield 'GTA6', F + 'gta6/gta6_drive.mp4', [(m['t'], m['box']) for m in a['gta6']]
def vit_alone(fr, seed, wh):
    v = FU._vit(fr[0], *seed, wh); P = [seed]
    for i in range(1, len(fr)):
        ok, b = v.update(fr[i]); P.append((b[0] + b[2] / 2, b[1] + b[3] / 2) if ok and b[2] > 0 else P[-1])
    return np.array(P, float), []
V = (('rules', {}), ('rules+bg', dict(self_bg=True)), ('rules+moving', dict(anim_relock=True)), ('rules+both', dict(self_bg=True, anim_relock=True)))
if __name__ == '__main__':
    out, seeds = {}, []
    for name, path, m in clips():
        t0, b = m[0]; t1 = m[-1][0] + .1; seed = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2); wh = (b[2] - b[0], b[3] - b[1])
        f10, _ = TR.read_frames(path, t0, t1, 10.0); c, _ = TR.camera_offsets(f10, ~TR.glitch_mask(f10))
        im = f10[0].copy(); cv2.rectangle(im, (b[0], b[1]), (b[2], b[3]), (0, 0, 255), 2); cv2.putText(im, name, (8, 290), 0, .7, (0, 0, 255), 2); seeds.append(im); del f10
        n = int((t1 - t0) * 30); tq = np.arange(n) / 30; cam = np.c_[np.interp(tq, np.arange(len(c)) / 10, c[:, 0]), np.interp(tq, np.arange(len(c)) / 10, c[:, 1])]
        runs = {'parked': (np.tile(seed, (n, 1)), []), 'VitTrack': vit_alone(Lazy(path, t0, t1, 30.0), seed, wh)}
        for lab, kw in V: runs[lab] = FU.fuse_track(Lazy(path, t0, t1, 30.0), seed, cam, box=wh, **kw)
        row = []
        for lab, (P, ev) in runs.items():
            hit = [bool(x0 <= P[i][0] <= x1 and y0 <= P[i][1] <= y1) for t, (x0, y0, x1, y1) in m[1:] for i in [min(n - 1, round((t - t0) * 30))]]
            row.append(f'{lab} {sum(hit)}/{len(hit)}' + (f' (relocks {len(ev)})' if ev else ''))
        print(f'{name:13s}', ' | '.join(row), flush=True)
        out[name] = dict(path=path, t0=t0, t1=t1, marks=m, cam=cam, runs=runs)
    pickle.dump(out, open(S + 'general.pkl', 'wb')); cv2.imwrite(S + 'general_seeds.png', np.vstack([np.hstack(seeds[:3]), np.hstack(seeds[3:])]))
