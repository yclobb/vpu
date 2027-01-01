"""art.py on changes put in at known times: another place scrolls in over 1 s / all colours shift over 0.6 s / only the top half's colours shift. 7 videos, 2 not games.
chance = how often a random moment would have counted as found."""
import cv2, numpy as np, synth_test as Y, art, pickle, sys
def hue(f, k): q = cv2.cvtColor(f, cv2.COLOR_BGR2HSV).astype(int); q[..., 0] = (q[..., 0] + k) % 180; return cv2.cvtColor(q.astype(np.uint8), cv2.COLOR_HSV2BGR)
def inject(F, fps, other, rng):
    F = F.copy(); G = []; n, H, W = F.shape[:3]; i = int(5 * fps)
    while i < n - 5 * fps:
        kind = ('scrolls in', 'colours shift', 'top half shifts')[rng.integers(3)]; was = F[i].copy()
        if kind == 'scrolls in':
            o = other[rng.integers(len(other))]; s = int(rng.integers(0, max(1, len(o) - (n - i)))); m = min(n - i, len(o) - s); d = int(fps)
            for q in range(min(m, d)): x = round(W * q / d); F[i + q, :, :W - x] = F[i + q, :, x:].copy() if x else F[i + q]; F[i + q, :, W - x:] = o[s + q][:, :x]
            F[i + d:i + m] = o[s + d:s + m]; n = i + m; F = F[:n]; mid = i + d / 2
        else:
            k = int(rng.integers(40, 140)); d = int(.6 * fps); b = H if kind == 'colours shift' else H // 2
            for j in range(i, n): a = min(1, (j - i) / d); F[j, :b] = (F[j, :b] * (1 - a) + hue(F[j, :b].copy(), k) * a).astype(np.uint8)
            mid = i + d / 2
        j = min(n - 1, i + int(fps) + 1)
        if np.abs(was.astype(int) - F[j]).max(2).mean() >= 25: G.append((mid, kind))       # a change nobody could see doesn't count
        i += int(rng.uniform(5, 9) * fps)
    return F, G
if __name__ == '__main__':
    D = Y.load(); grid = [(l, t) for l in (.35, .45, .55, .65) for t in (1.2, 1.5, 2.0)]; Q = {}
    for k, (T, F, fps) in D.items():
        for s in range(3):
            G2, G = inject(F, fps, [v[1] for v in D.values()], np.random.default_rng(s * 100 + len(k))); t = np.arange(len(G2)) / fps
            ix = np.unique(np.searchsorted(t, np.arange(t[0], t[-1], .2)).clip(0, len(t) - 1)); Q[k, s] = (t[ix], art.score(t[ix], art.looks(G2[ix])), [(i / fps, c) for i, c in G])
        ix = np.unique(np.searchsorted(T, np.arange(T[0], T[-1], .2)).clip(0, len(T) - 1)); Q[k, 'plain'] = (T[ix], art.score(T[ix], art.looks(F[ix])), [])
    def pick(T, s, least, times):
        v = s[:, 0] * (s[:, 1] >= times); E = []
        for i in np.argsort(-v):
            if v[i] < least: break
            if all(abs(T[i] - e) > art.BEFORE for e in E): E.append(T[i])
        return np.array(E)
    for l, tm in grid:
        per = {}; ch = []; kinds = {}; plain = {}
        for (k, s), (T, sc, G) in Q.items():
            E = pick(T, sc, l, tm)
            if s == 'plain': plain[k] = len(E) / (T[-1] - T[0]) * 60; continue
            for g, c in G: hit = len(E) > 0 and np.abs(E - g).min() <= 1; per.setdefault(k, []).append(hit); kinds.setdefault(c, []).append(hit)
            ch.append(np.mean([len(E) > 0 and np.abs(E - u).min() <= 1 for u in np.arange(T[0] + 3, T[-1] - 3, .5)]))
        print(f'least {l} times {tm}: found {np.mean(sum(per.values(), [])) * 100:.0f}% (worst video {min(np.mean(v) for v in per.values()) * 100:.0f}%), chance {np.mean(ch) * 100:.0f}% | ' + ', '.join(f'{c} {np.mean(v) * 100:.0f}%' for c, v in kinds.items()) + ' | untouched, per min: ' + ', '.join(f'{k} {v:.0f}' for k, v in plain.items()))
