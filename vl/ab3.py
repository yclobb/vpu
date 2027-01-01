"""Blind test of even_plus (frozen before the videos were chosen): p = 20 even frames + measured times; q = 22 even frames."""
import sys, cv2, numpy as np, os, shutil, even_plus as E, when_to_look as W
from fractions import Fraction
S = sys.argv[1] + '/ab9/'; D = '../footage/blind2/'
import av
for k in ('fez', 'oo'):
    src, p = D + k + '.webm', D + k + '.mp4'
    if not os.path.exists(p):                                   # constant 30 fps so seeking by time is exact
        c = av.open(src); st = c.streams.video[0]; vw = None; n = 0
        for f in c.decode(st):
            im = cv2.resize(f.to_ndarray(format='bgr24'), (640, 360), interpolation=cv2.INTER_AREA)
            vw = vw or cv2.VideoWriter(p, cv2.VideoWriter_fourcc(*'mp4v'), 30, (640, 360))
            while n / 30 <= float(f.time): vw.write(im); n += 1
        vw.release()
    c = cv2.VideoCapture(p); T1 = c.get(7) / 30; T, Q, fps = W.sigs(p, 0, T1, 10.); x = E.text(E.events(T, Q, fps), T1)
    a = E.frames(p, np.linspace(0, T1 - .5, 20), S + k + '_p'); open(S + k + '_p/times.txt', 'w').write(x + '\n')
    ts = np.linspace(0, T1 - .5, 22); b = E.frames(p, ts[:20], S + k + '_q') + E.frames(p, ts[20:], S + k + '_q2', cols=2); shutil.move(S + k + '_q2/sheet_0.png', S + k + '_q/sheet_1.png'); os.rmdir(S + k + '_q2')
    E.frames(p, np.arange(0, T1 - .5, 2), S + k + '_dense'); print(k, f'{T1:.0f}s', 'p', a, '+', len(x) // 3, 'q', b); print(x)
