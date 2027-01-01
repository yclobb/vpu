"""2x2 comparison video: old subject finder | VitTrack alone | multi-target lock | fused. Same GD footage, H.264."""
import sys, time, pickle, numpy as np, cv2, av
sys.path.insert(0, '../attention'); import footage, track as TR, fuse as FU, multilock as ML, subject_track as STK
exec(open('C:/Users/liu98/AppData/Local/Temp/claude/s/465715705052/scratchpad/gt_player/score.py').read().split('def score')[0])
from eval_trackers import Lazy
KEY, T0, T1 = '1206', 8.0, 81.0
OUT = 'C:/Users/liu98/AppData/Local/Temp/claude/s/465715705052/scratchpad/trackers_grid_1206.mp4'
path = footage.CLIPS[KEY][0]; clk = time.time()
def log(*a): print(f'[{time.time()-clk:5.0f}s]', *a, flush=True)
# 1) old finder at 10 fps (no seed needed)
g = stream(path, T0, T1, 3); per = STK.candidates('1206_full10', g); sel = STK.select(per, False, True)
ftimes = np.array(g.times if g.times else [T0 + k / 10 for k in range(len(sel))])
fin = [None if b is None else (b['x'] + b['w'] / 2, b['y'] + b['h'] / 2) for b in sel]
log('finder done', len(fin), 'picks', sum(p is not None for p in fin))
k0 = next(k for k, p in enumerate(fin) if p is not None); seed = fin[k0]; s0 = float(ftimes[k0])
log('all trackers start from the finder pick at', round(s0, 2), 's', seed)
# 2) camera
f10, _ = TR.read_frames(path, s0, T1, 10.0); cam10, _ = TR.camera_offsets(f10, ~TR.glitch_mask(f10)); del f10
def camq(fps, n):
    tq = np.arange(n) / fps
    return np.c_[np.interp(tq, np.arange(len(cam10)) / 10, cam10[:, 0]), np.interp(tq, np.arange(len(cam10)) / 10, cam10[:, 1])]
# 3) trackers
import os
FUS = list(np.load(OUT + '.tracks.npy', allow_pickle=True)[0]) if os.path.exists(OUT + '.tracks.npy') else FU.fuse_track(Lazy(path, s0, T1, 30.0), seed, camq(30.0, 2187))[0]; log('fused ready')
fr = Lazy(path, s0, T1, 30.0); p = cv2.TrackerVit_Params(); p.net = FU.MODEL; v = cv2.TrackerVit_create(p)
v.init(fr[0], (int(seed[0] - 16), int(seed[1] - 16), 32, 32)); VIT = [seed]
for i in range(1, len(fr)):
    ok, b = v.update(fr[i]); VIT.append((b[0] + b[2] / 2, b[1] + b[3] / 2) if ok and b[2] > 0 else None)
log('vit lost frames', sum(p is None for p in VIT), 'of', len(VIT))
log('vit done')
fr = Lazy(path, s0, T1, 10.0); MUL = ML.multi_lock(fr, seed, camq(10.0, len(fr)))[0]; log('multi done')
print('lens fin', len(fin), 'ftimes', len(ftimes), flush=True)
# 4) render
names = ['Old subject finder', 'VitTrack alone', 'Multi-target lock (Lucas)', 'Fused (VitTrack + Lucas rules)']
cols = [(0, 200, 255), (255, 120, 0), (0, 255, 0), (255, 0, 255)]
out = av.open(OUT, 'w'); st = out.add_stream('libx264', rate=30); st.width, st.height = 960, 600; st.pix_fmt = 'yuv420p'
st.options = {'crf': '28', 'preset': 'veryfast'}
fr = Lazy(path, s0, T1, 30.0)
for i in range(len(fr)):
    t = s0 + i / 30; f = fr[i]
    kf = min(len(fin) - 1, int(np.searchsorted(ftimes, t, 'right') - 1)); pf = fin[kf] if kf >= 0 else None
    pts = [pf, VIT[i], MUL[min(len(MUL) - 1, int(i / 3))], FUS[i]]
    tiles = []
    for name, c, pt in zip(names, cols, pts):
        im = f.copy()
        if pt is not None and (pt[0] >= 1 or pt[1] >= 1): x, y = map(int, pt); cv2.rectangle(im, (x - 16, y - 16), (x + 16, y + 16), c, 2)
        if pt is None or (pt[0] < 1 and pt[1] < 1): cv2.putText(im, 'LOST / no pick', (150, 160), 0, 0.7, c, 2)
        cv2.rectangle(im, (0, 0), (480, 24), (0, 0, 0), -1); cv2.putText(im, name, (6, 17), 0, 0.55, c, 1)
        cv2.putText(im, f'{t:5.1f}s', (420, 292), 0, 0.45, (255, 255, 255), 1); tiles.append(im)
    grid = np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])])
    for pk in st.encode(av.VideoFrame.from_ndarray(cv2.cvtColor(grid, cv2.COLOR_BGR2RGB), format='rgb24')): out.mux(pk)
for pk in st.encode(): out.mux(pk)
out.close(); log('video written', OUT)
