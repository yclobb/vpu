"""Exact answers for ANY footage: put flashes and cuts at known random times into every video we have, then see what comes back.
Nothing here is labelled from a game.  python synth_test.py  -> found per kind and per video, worst video shown."""
import sys, glob, cv2, numpy as np, sudden as S
CLIPS = {'anime': ('../footage/anime/levia.mp4', 0, 50), 'film': ('../footage/blind2/oo.mp4', 60, 120), 'fez': ('../footage/blind2/fez.mp4', 60, 120), 'gta': ('../footage/gta6/gta6_drive.mp4', 0, 22),
         'supertux': ('../footage/supertux8/st8.mp4', 30, 90), 'xonotic': ('../footage/xonotic/xonotic.mp4', 0, 29), 'slaughter': ('../footage/slaughterhouse/slaughter_full.mp4', 0, 60)}
def load(): return {k: S.small(*v) for k, v in CLIPS.items()}
def inject(F, fps, other, rng, every=2.5):
    """-> frames with events, [(time index, kind)]; cuts go to another part of this or another video"""
    F = F.copy(); n, H, W = F.shape[:3]; G = []; y, x = np.mgrid[0:H, 0:W]; i = int(fps)
    while i < n - fps:
        kind = ('flash', 'screen flash', 'scene change')[rng.integers(3)]; d = int(rng.integers(1, 4))
        if kind == 'scene change':
            o = other[rng.integers(len(other))]; s = int(rng.integers(0, max(1, len(o) - (n - i)))); m = min(n - i, len(o) - s); a, b = F[i - 1].astype(int), o[s].astype(int)
            if np.abs(a - b).max(2).mean() < 25: i += 1; continue                 # two near-identical pictures are not a cut anyone would see
            F[i:i + m] = o[s:s + m]; n = i + m; F = F[:n]
        else:
            col = np.array([(255, 255, 255), (80, 170, 255), (255, 120, 200), (255, 230, 120)][rng.integers(4)], np.float32)
            if kind == 'flash': r = rng.uniform(.04, .12) * W; w = np.exp(-(((x - rng.uniform(.15, .85) * W) ** 2 + (y - rng.uniform(.15, .85) * H) ** 2) / (2 * r * r))) * rng.uniform(.7, 1)
            else: w = np.full((H, W), rng.uniform(.35, .8))
            for q in range(d): F[i + q] = (F[i + q] * (1 - w[..., None]) + col * w[..., None]).astype(np.uint8)
            if np.abs(F[i].astype(int) - F[i - 1]).max(2).max() < 60: i += 1; continue   # white on white: nothing to see
        G.append((i, kind)); i += int(rng.uniform(.5, 1.5) * every * fps)
    return F, G
def run(detect, seeds=3, data=None):
    D = data or load(); K = ('flash', 'screen flash', 'scene change'); R = {}
    for k, (T, F, fps) in D.items():
        for s in range(seeds):
            rng = np.random.default_rng(s * 100 + len(k)); G2, G = inject(F, fps, [v[1] for v in D.values()], rng); t = np.arange(len(G2)) / fps; P = detect(t, G2, fps)
            for i, kind in G:
                near = [q for q in P if abs(q[0] - t[i]) <= .15]; R.setdefault(k, {}).setdefault(kind, []).append((bool(near), any(q[1] == kind for q in near)))
            base = [q for q in P if min([abs(q[0] - t[i]) for i, _ in G] or [9]) > .4]; R[k].setdefault('extra', []).append(len(base) / (len(G2) / fps) * 60)
    print(f"{'':10s}" + ''.join(f'{c:>26s}' for c in K) + '   others listed per min'); tot = {c: [] for c in K}
    for k, r in R.items():
        print(f'{k:10s}' + ''.join(f"{np.mean([a for a, _ in r[c]]) * 100:10.0f}% found {np.mean([b for _, b in r[c]]) * 100:4.0f}% named" for c in K) + f"{np.mean(r['extra']):10.0f}"); [tot[c].append(np.mean([b for _, b in r[c]])) for c in K]
    print('named right: ' + ', '.join(f'{c} mean {np.mean(v) * 100:.0f}% worst {min(v) * 100:.0f}%' for c, v in tot.items())); return R
