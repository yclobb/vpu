"""Small changes in places that are usually still (HUD, captions, scores): one rule for every clip.
A cell changes when its full-size difference to 0.2 s earlier is far above its own usual difference."""
import sys, cv2, numpy as np
from looks import clips
GW, GH, FPS = 28, 16, 5          # 840x470 -> 30x29 px cells, 5 frames a second

def frames(path, fps=FPS):
    cap = cv2.VideoCapture(path); src = cap.get(5); k = max(1, round(src/fps)); out, T, i = [], [], 0
    while True:
        ok = cap.grab()
        if not ok: break
        if i % k == 0:
            ok, f = cap.retrieve(); out.append(cv2.cvtColor(cv2.resize(f, (840, 470), interpolation=3), 6)); T.append(i/src)
        i += 1
    return np.array(T), np.array(out)

def cells(F):
    d = np.abs(F[1:, :464].astype(np.int16) - F[:-1, :464]).astype(np.float32)        # change per frame, 464 = 16 x 29
    return d.reshape(len(d), GH, 29, GW, 30).mean((2, 4))

def changes(path, cut=False):
    T, F = frames(path); F = F[:, :464]
    d = np.abs(F[1:].astype(np.int16) - F[:-1])                                  # per-pixel change per frame
    whole = (d > 25).mean((1, 2))                                                # share of the whole screen that changed (cuts ~ most of it)
    still = np.median(d, 0) < 3                                                  # pixels that are almost always unchanged (HUD, captions, logos)
    jump = (d > 40) & still                                                      # such a pixel suddenly changes
    n = jump.reshape(len(d), GH, 29, GW, 30).sum((2, 4)); m = still.reshape(GH, 29, GW, 30).sum((1, 3))
    hit = (n >= 20) & (n >= .15*np.maximum(m, 1))                                # enough of a cell's still pixels flip at once
    return (T[1:], hit, m > 100, whole) if cut else (T[1:], hit, m > 100)

if __name__ == '__main__':
    c = sys.argv[1]; T, hit, still = changes(clips()[c])
    print(c, 'usually-still cells', int(still.sum()), 'of', still.size)
    for i in np.nonzero(hit.any((1, 2)))[0]:
        ys, xs = np.nonzero(hit[i])
        if float(sys.argv[2]) <= T[i] <= float(sys.argv[3]): print(f'{T[i]:.1f}s cells {len(ys)} at x {xs.min()/GW:.2f}-{(xs.max()+1)/GW:.2f}, y {ys.min()/GH:.2f}-{(ys.max()+1)/GH:.2f}')
