"""VL layer `sudden`: ONE detector for small flashes, whole-screen flashes and scene changes, with time, place and colour, so
Claude knows which frame to open. One law, no game rules: a spot is new if its colour is outside everything that was NEAR it a
moment ago; things that only moved are still near, so they don't count.   python sudden.py VIDEO T0 T1"""
import sys, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
W, H, FPS = 160, 90, 15

def small(path, t0, t1, workers=8):
    c = cv2.VideoCapture(path); vf = c.get(5); step = max(1, round(vf / FPS)); a, b = round(t0 * vf), min(round(t1 * vf), int(c.get(7)))
    size = max(step, -(-(b - a) // (step * workers)) * step)
    def part(s):
        c = cv2.VideoCapture(path); c.set(1, s); o = []
        for i in range(s, min(s + size, b)):
            if not c.grab(): break
            if (i - s) % step == 0: o.append((i / vf, cv2.resize(c.retrieve()[1], (W, H), interpolation=cv2.INTER_AREA)))
        return o
    with ThreadPoolExecutor(workers) as ex: R = [r for p in ex.map(part, range(a, b, size)) for r in p]
    return np.array([t for t, _ in R]), np.stack([f for _, f in R]), vf / step

def novelty(F, fps, thr=40, area=.01, reach=2, span=.27, workers=8):
    """how far each cell's colour is outside what the picture shows there at other moments, ONCE MOTION IS UNDONE (OpenCV's DIS flow).
    -> new: against the moments up to `span` s before; gone: new AND also unlike `span` s after. Looking as far back as ahead matters:
    otherwise the normal picture returning after a flash looks new. Frames with almost nothing new skip the slower comparisons."""
    n, h, w = F.shape[:3]; gy, gx = np.mgrid[0:h, 0:w].astype(np.float32); k = np.ones((2 * reach + 1,) * 2, np.uint8); G = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in F]
    far = max(1, round(span * fps)); lags = sorted({1, max(1, round(span * fps / 2)), far}); new = np.zeros((n, h, w), np.float32); gone = np.zeros((n, h, w), np.float32)
    def part(ix):
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
        def unlike(i, j):
            fl = dis.calc(G[i], G[j], None); x, y = gx + fl[..., 0], gy + fl[..., 1]; p = cv2.remap(F[j], x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            d = cv2.max(cv2.subtract(F[i], cv2.dilate(p, k)), cv2.subtract(cv2.erode(p, k), F[i])).max(2); d[(x < 0) | (y < 0) | (x > w - 1) | (y > h - 1)] = 0; return d
        for i in ix:
            if i == 0: continue
            d = unlike(i, i - 1)
            if (d > thr).mean() >= area:
                for L in lags[1:]:
                    if i - L >= 0: d = np.minimum(d, unlike(i, i - L))
                if i + far < n: gone[i] = np.minimum(d, unlike(i, i + far))
            new[i] = d
    with ThreadPoolExecutor(workers) as ex: list(ex.map(part, [np.arange(s, n, workers) for s in range(workers)]))
    return new, gone

def still(F, i, lim=1.0):
    if i < 4: return False
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); g = [cv2.cvtColor(F[j], cv2.COLOR_BGR2GRAY) for j in (i - 4, i - 2, i - 1)]
    return all(np.median(np.hypot(*cv2.split(d.calc(a, b, None)))) < lim for a, b in ((g[0], g[1]), (g[1], g[2])))

def outside(F, i, bx, by, bw, bh):
    o = np.ones(F.shape[1:3], bool); o[by:by + bh, bx:bx + bw] = False
    return float(np.abs(F[max(0, i - 2)].astype(int) - F[min(len(F) - 1, i + 2)].astype(int)).max(2)[o].mean())

def events(T, F, fps, thr=40, times=6, area=.01):
    """one rule for all three. A moment = new picture over `area` of the screen, the most within 0.15 s, `times` the usual of the 2 s around.
    Over half the screen and stays = scene change; over half and soon gone = screen flash; less and soon gone = flash.
    Less and stays: a wall coming into view enters at a screen EDGE; an overlay/pop-up/inset appears whole in the interior ->
    listed as `appear` only if its region is >= 5% of the screen, its box doesn't touch the frame edge, and the VIEW WAS STILL
    just before (median flow < 1 px/frame at 160 wide over the 4 frames before): turning cameras reveal interior regions too.
    If the picture OUTSIDE that box also changed (mean max-channel diff 2 frames each side > 32) it is a cut the 'over half'
    test missed (letterbox bars, soft shots) and is listed as scene change. Overlay 27/22 vs missed cuts 37-58 (test20, n=1 overlay). Levels: plain halfway points, checked by synth_test.py on every video."""
    A, B = novelty(F, fps, thr, area); n = (A > thr).mean((1, 2)); g = (B > thr).mean((1, 2)); r = max(1, round(.15 * fps)); w = max(2, round(fps)); E = []
    for i in range(1, len(n)):
        if n[i] < area or n[i] < n[max(0, i - r):i + r + 1].max() or (n[max(0, i - r):i] == n[i]).any() or n[i] < times * np.median(n[max(0, i - w):i + w + 1]): continue
        wide = (cv2.resize((A[i] > thr).astype(np.float32), (8, 5), interpolation=cv2.INTER_AREA) > .1).mean() >= .5; gone = g[i] >= .5 * n[i]
        m = cv2.morphologyEx((A[i] > thr).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); k, lab, st, ce = cv2.connectedComponentsWithStats(m)
        if k < 2: continue
        j = 1 + int(np.argmax([A[i][lab == q].sum() for q in range(1, k)])); sel = (lab == j) & (A[i] > thr)
        bx, by, bw, bh = st[j][:4]; inner = bx > 0 and by > 0 and bx + bw < W and by + bh < H
        if not (wide or gone or (inner and bw * bh >= .05 * W * H and still(F, i))): continue
        E.append(dict(t=float(T[i]), kind='screen flash' if wide and gone else 'flash' if gone else 'scene change' if wide or outside(F, i, bx, by, bw, bh) > 32 else 'appear', w=bw / W, h=bh / H, x=ce[j][0] / W, y=ce[j][1] / H, share=float(n[i]), c=F[i][sel & (A[i] >= np.percentile(A[i][sel], 75))].mean(0)))   # colour of the MOST changed pixels: a region's mean mixes in background
    return E

def colour(c):
    h, s, v = cv2.cvtColor(np.uint8([[c]]), cv2.COLOR_BGR2HSV)[0, 0]
    if v < 50: return 'black'
    if s < 50: return 'white' if v > 190 else 'grey'
    return ('dark ' if v < 110 else '') + next(n for lim, n in ((8, 'red'), (22, 'orange'), (34, 'yellow'), (85, 'green'), (100, 'cyan'), (130, 'blue'), (165, 'purple'), (181, 'red')) if h <= lim)

def slow(T, F, fps, E, step=.4, thr=40):
    """fades and wipes: the same rule on pictures `step` s apart, over half the screen new, where no sudden scene change is listed"""
    k = max(1, round(step * fps)); G, t = F[::k], T[::k]; n = (novelty(G, 1 / step, thr)[0] > thr).mean((1, 2)); S = [e['t'] for e in E if e['kind'] == 'scene change']
    return [dict(t=float(t[i] - step / 2), kind='scene change') for i in range(1, len(G)) if n[i] >= .5 and n[i] >= n[i - 1:i + 2].max() and min([abs(t[i] - u) for u in S] or [9]) > step + .3]

def find(path, t0, t1):
    T, F, fps = small(path, t0, t1)
    if len(T) < 2: return []
    E = events(T, F, fps); return sorted(E + slow(T, F, fps, E), key=lambda e: e['t'])

def text(E):
    K = lambda k: [e for e in E if e['kind'] == k]; J = []
    for e in K('scene change'):                                             # many in a row = one stretch
        if J and e['t'] - J[-1][1] <= 1: J[-1][1] = e['t']; J[-1][2] += 1
        else: J.append([e['t'], e['t'], 1])
    return '\n'.join(['scene changes (s): ' + (', '.join(f'{a:.1f}' if n == 1 else f'{a:.1f}-{b:.1f} (x{n})' for a, b, n in J) or 'none'),
                      'whole-screen flashes (s, colour): ' + (', '.join(f"{e['t']:.2f} {colour(e['c'])}" for e in K('screen flash')) or 'none'),
                      'small flashes, or something passing fast (s at place 0-1 across,down, colour): ' + ('; '.join(f"{e['t']:.2f} at {e['x']:.2f},{e['y']:.2f} {colour(e['c'])}" for e in K('flash')) or 'none')])

if __name__ == '__main__':
    import time; w = time.time(); x = text(find(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]))); print(f'{time.time() - w:.1f}s, ~{len(x) // 3} tokens'); print(x)
