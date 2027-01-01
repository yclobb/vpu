"""WHEN should Claude look? New things and scene changes first, inside a look budget (Lucas 12-13: 2 -> 0.5 looks/s, lower
is better). Existing method: greedy facility location (pick the few frames that best stand in for all the others;
arXiv 2603.20180 uses it with a relevance term), half on picture likeness, half on closeness in time. Nothing tuned.
Then the VPU says WHEN: every stretch between picture jumps is matched to the look it resembles most.
  python when_to_look.py VIDEO T0 T1 OUTDIR N_LOOKS | --rate 0.5"""
import sys, os, math, argparse, cv2, numpy as np, scenes

def _part(path, start, stop, step):
    c = cv2.VideoCapture(path); c.set(1, start); out = []
    for i in range(start, stop):
        if not c.grab(): break
        if (i - start) % step == 0: out.append((i, scenes.sig(cv2.resize(c.retrieve()[1], (426, 240), interpolation=cv2.INTER_AREA))))
    return out

def sigs(path, t0, t1, fps=5.0, workers=8):
    """signatures at ~fps; the video is cut into parts read side by side (same result as one pass, see scan_check)"""
    from concurrent.futures import ThreadPoolExecutor
    c = cv2.VideoCapture(path); vf = c.get(5); step = max(1, round(vf / fps)); a, b = round(t0 * vf), min(round(t1 * vf), int(c.get(7)))
    size = max(step, math.ceil((b - a) / step / workers) * step)      # whole steps, so every part samples the same frames
    with ThreadPoolExecutor(workers) as ex: R = [r for p in ex.map(lambda x: _part(path, x, min(x + size, b), step), range(a, b, size)) for r in p]
    return np.array([i / vf for i, _ in R]), [g for _, g in R], vf / step

def dmat(S):                                         # same distance as scenes.dist, all pairs
    A = np.array([s[0].ravel() for s in S]) / 255; H = np.array([s[1] for s in S])
    return np.array([np.abs(A - a).mean(1) + .5 * np.abs(H - h).sum(1) for a, h in zip(A, H)])

def cuts(S, fps, min_s=1.0):
    """picture jumps (flashes that come back don't count) -> start index of each stretch"""
    keep, scenes.sig = scenes.sig, lambda s: s
    try: M = scenes.markers(enumerate(S), fps)
    finally: scenes.sig = keep
    cut = [0]
    for t, m in M:
        if m == '!scene change': cut.append(round(t * fps))
        elif 'return' in m and len(cut) > 1: cut.pop()
    return [c for i, c in enumerate(cut) if i == 0 or c - cut[i - 1] >= min_s * fps]

def choose(T, D, n, cut):
    """new things first: the typical frame of any stretch unlike all looks so far (farthest first, at most half the looks);
    the rest by greedy facility location -> indices in time order"""
    sim = np.exp(-D / np.median(D)); near = np.exp(-np.abs(T[:, None] - T[None]) / ((T[-1] - T[0]) / n)); U = .5 * sim + .5 * near
    mid = [a + int(D[a:b, a:b].sum(0).argmin()) for a, b in zip(cut, cut[1:] + [len(T)])]
    L = np.diff(cut + [len(T)]); P = [mid[int(L.argmax())]]
    inner = np.median([np.median(D[a:b, m]) for a, b, m in zip(cut, cut[1:] + [len(T)], mid)])   # how much one stretch varies
    while len(P) < max(1, n // 2):
        d = [D[m, P].min() for m in mid]; k = int(np.argmax(d))
        if d[k] <= 2 * inner: break
        P.append(mid[k])
    best = U[:, P].max(1)
    for _ in range(min(n, len(T)) - len(P)):
        g = np.maximum(U, best[:, None]).sum(0); g[P] = -1; k = int(g.argmax()); P.append(k); best = np.maximum(best, U[:, k])
    return sorted(P)

def stretches(T, D, P, cut):
    """picture jumps -> stretches -> which look each resembles; neighbours with the same look merge"""
    cut, out = cut + [len(T)], []
    own = np.median([D[i, min(P, key=lambda p: D[i, p])] for i in range(len(T))])
    for a, b in zip(cut, cut[1:]):
        inside = [p for p in P if a <= p < b]; d = np.median(D[a:b][:, P], 0); k = P[int(d.argmin())]
        out.append([T[a], T[min(b, len(T) - 1)], [P.index(p) + 1 for p in inside], P.index(k) + 1, bool(d.min() > 3 * own)])
    return out

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('video'); p.add_argument('t0', type=float); p.add_argument('t1', type=float); p.add_argument('out'); p.add_argument('n', type=int, nargs='?'); p.add_argument('--rate', type=float, default=.5); a = p.parse_args()
    import time; w = time.time(); T, S, fps = sigs(a.video, a.t0, a.t1, 10.0); k = 5 if a.t1 - a.t0 > 120 else 2; cut = [c // k for c in cuts(S, fps)]; T, S = T[::k], S[::k]; D = dmat(S)
    n = a.n or int(a.rate * (a.t1 - a.t0)); P = choose(T, D, n, cut); R = stretches(T, D, P, cut)
    print(f'{n} looks = {n / (a.t1 - a.t0):.2f}/s; chosen in {time.time() - w:.1f}s'); print('looks at', [round(float(T[k]), 1) for k in P])
    for s, e, ins, k, far in R: print(f'{s:.1f}-{e:.1f}s: looks {ins} ' + ('' if ins else f'most like look {k}' + (' (but not close: unseen)' if far else '')))
    os.makedirs(a.out, exist_ok=True); c = cv2.VideoCapture(a.video); G = []
    for j, k in enumerate(P):
        c.set(1, round(T[k] * c.get(5))); f = cv2.resize(c.read()[1], (320, 180), interpolation=cv2.INTER_AREA); lab = f'#{j + 1} {T[k]:.0f}s'
        cv2.putText(f, lab, (5, 17), 0, .5, (0, 0, 0), 4); cv2.putText(f, lab, (5, 17), 0, .5, (0, 255, 255), 1); G.append(f)
    while len(G) % 5: G.append(np.zeros_like(G[0]))
    for s in range(0, len(G), 20): cv2.imwrite(f'{a.out}/looks_{s // 20}.png', np.vstack([np.hstack(G[r:r + 5]) for r in range(s, min(s + 20, len(G)), 5)]))
