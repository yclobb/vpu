"""Hybrid loop (Lucas 12-13): Claude says WHAT is in a few frames and roughly where; a stock tracker carries each box
between those looks and works out WHEN things start and end; it asks for another look when it is lost.
No rules about any game here: the only inputs are scene cuts, Claude's boxes and the tracker's own state.

  python lookloop.py VIDEO T0 T1 WORKDIR [--gap 4] [--looks 20] [--track Vit|MIL|...]
Run it, open WORKDIR/ask_*.png, append answers to WORKDIR/looks.txt, run it again; repeat until it asks for nothing.
looks.txt (pixels on the 480x300 tile):      @3.0
                                             car 195 160 283 255
An object missing from a look = it is not visible at that moment."""
import sys, os, math, argparse, cv2, numpy as np
import scenes, fuse as FU
from eval_trackers import Lazy
FPS, W, H = 30.0, 480, 300
tok_img = math.ceil(W / 28) * math.ceil(H / 28)                     # Anthropic's formula: one token per 28x28 block

def make(kind, f, box):
    x0, y0, x1, y1 = box
    if kind == 'Vit': return FU._vit(f, (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0, y1 - y0))
    c = getattr(cv2, f'Tracker{kind}_create', None) or getattr(cv2, f'Tracker{kind}').create
    v = c(); v.init(f, (int(x0), int(y0), int(x1 - x0), int(y1 - y0))); return v

def carry(F, box, kind, lo=.5, hi=2.0):
    """-> centres, size, alarm index (None = never lost). Lost = tracker says so, or its box grew/shrank 2x since the
    look: after that it searches the wrong area. From the alarm on the last good position is held."""
    v = make(kind, F[0], box); w, h = box[2] - box[0], box[3] - box[1]; a = math.sqrt(w * h)
    P = [((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)]
    for i, f in enumerate(F[1:], 1):
        ok, q = v.update(f); r = math.sqrt(max(q[2] * q[3], 0)) / a if ok else 0
        if not lo < r < hi: return P + [P[-1]] * (len(F) - i), i
        P.append((q[0] + q[2] / 2, q[1] + q[3] / 2))
    return P, None

def meet(F, a, b, kind):
    """Box a on the first frame, box b on the last (two looks): carry forward from a and backward from b, blend where both
    hold, straight line where neither does. -> centres, (first, last) frame of the uncovered gap or None"""
    n = len(F); A, ia = carry(F, a, kind); B, ib = carry(F[::-1], b, kind); B = B[::-1]
    ga = n if ia is None else ia; gb = -1 if ib is None else n - 1 - ib; P = []
    for i in range(n):
        fa, fb = i < ga, i > gb; w = i / max(n - 1, 1) if fa == fb else float(fb); p, q = A[i], B[i]
        if not fa and not fb: p, q, w = A[ga - 1], B[gb + 1], (i - ga + 1) / (gb - ga + 2)
        P.append((p[0] * (1 - w) + q[0] * w, p[1] * (1 - w) + q[1] * w))
    return P, ((ga, gb) if gb - ga > 0 else None)

def read_looks(p):
    L = {}
    for l in open(p, encoding='utf-8') if os.path.exists(p) else []:
        s = l.split('#')[0].split()
        if not s: continue
        if s[0][0] == '@': cur = L.setdefault(round(float(s[0][1:]), 2), {})
        else: cur[' '.join(s[:-4])] = tuple(map(float, s[-4:]))
    return L

def cuts(path, t0, t1):
    c = cv2.VideoCapture(path); n = max(1, round(c.get(5) / 10)); fr = Lazy(path, t0, t1, 10.0); c.release()
    m = scenes.markers(((i, fr[i].copy()) for i in range(len(fr))), 10.0); out = []
    for t, s in m:
        if s == '!scene change': out.append(t + t0)
        elif 'return' in s and out: out.pop()                         # a flash that came back is not a new scene
    return out

def run(path, t0, t1, work, gap=4.0, max_looks=20, kind='Vit'):
    os.makedirs(work, exist_ok=True); L = read_looks(os.path.join(work, 'looks.txt')); ts = sorted(L); C = cuts(path, t0, t1)
    ask = {}
    if not ts:                                                        # round 1: start, after each cut, and never longer than gap
        for a, b in zip([t0] + C, C + [t1]):
            s = min(a + (.3 if a > t0 else 0), b - .05); k = max(1, math.ceil((b - s) / gap))
            for j in range(k): ask[round(s + j * (b - s) / k, 2)] = 'cut' if j == 0 else 'routine'
    tracks = {}; ends = {}; starts = {}
    for k, t in enumerate(ts):
        nxt = ts[k + 1] if k + 1 < len(ts) else t1; cut = next((c for c in C if t < c < nxt), None); stop = cut or nxt
        n = max(1, round((stop - t) * FPS)); fr = Lazy(path, t, stop + .1, FPS); F = [fr[i].copy() for i in range(min(n + 1, len(fr)))]
        for name, box in L[t].items():
            here_next = nxt in L and name in L[nxt] and not cut
            if here_next:
                P, hole = meet(F, box, L[nxt][name], kind); tracks.setdefault(name, []).append((t, P))
                if hole and (hole[1] - hole[0]) / FPS > .5: ask[round(t + sum(hole) / 2 / FPS, 2)] = f'lost {name}'
                continue
            P, al = carry(F, box, kind); tracks.setdefault(name, []).append((t, P))
            if al is not None:
                ta = round(t + al / FPS, 2)
                if not (nxt in L and nxt - ta < .5) and t1 - ta > .3 and al / FPS > .1: ask[ta] = f'lost {name}'
            ends.setdefault(name, []).append((t + (al if al is not None and al < len(F) else len(F) - 1) / FPS, 'lost' if al is not None and al < len(F) - 3 else 'cut' if cut else 'last seen'))
        if k and not any(ts[k - 1] < c <= t for c in C):              # new since the previous look: run backwards to when it came in
            new = [n_ for n_ in L[t] if n_ not in L[ts[k - 1]]]
            if new:
                fr = Lazy(path, ts[k - 1], t + .1, FPS); B = [fr[i].copy() for i in range(round((t - ts[k - 1]) * FPS) + 1)][::-1]
                for n_ in new:
                    P, al = carry(B, L[t][n_], kind); s = t - ((al or len(B)) - 1) / FPS
                    starts.setdefault(n_, []).append((s, 'found backwards')); tracks[n_].insert(-1, (s, P[:al][::-1]))
        else:
            for n_ in L[t]: starts.setdefault(n_, []).append((max([t0] + [c for c in C if c <= t]), 'cut' if k else 'start'))
    for f in os.listdir(work):
        if f.startswith('ask_'): os.remove(os.path.join(work, f))
    room = max_looks - len(ts); A = sorted(ask)[:] if not ts else sorted(ask)
    A = [t for i, t in enumerate(A) if i == 0 or t - A[i - 1] >= .15][:max(room, 0)]
    for s in range(0, len(A), 6):
        tiles = []
        for t in A[s:s + 6]:
            im = Lazy(path, t, t + .2, FPS)[0].copy()
            for x in range(0, W, 50): cv2.line(im, (x, 0), (x, 8 if x % 100 else 14), (0, 255, 255), 1)
            for y in range(0, H, 50): cv2.line(im, (0, y), (8 if y % 100 else 14, y), (0, 255, 255), 1)
            cv2.putText(im, f'@{t:.2f}', (18, 24), 0, .6, (0, 0, 0), 4); cv2.putText(im, f'@{t:.2f}', (18, 24), 0, .6, (0, 255, 255), 1); tiles.append(im)
        while len(tiles) % 3: tiles.append(np.zeros((H, W, 3), np.uint8))
        cv2.imwrite(os.path.join(work, f'ask_{s // 6}.png'), np.vstack([np.hstack(tiles[r:r + 3]) for r in range(0, len(tiles), 3)]))
    out = []
    for n_ in sorted(tracks, key=lambda n: starts.get(n, [(0,)])[0][0]):
        iv = []
        for (s, sw), (e, ew) in zip(starts.get(n_, []), ends.get(n_, [])):
            if iv and s - iv[-1][1] < .5: iv[-1][1], iv[-1][3] = e, ew   # same name on both sides of a 'cut' = it never left
            else: iv.append([s, e, sw, ew])
        out += [f'{n_}: {s:.1f}-{e:.1f}s ({sw} -> {ew})' for s, e, sw, ew in iv]
    txt = open(os.path.join(work, 'looks.txt'), encoding='utf-8').read() if ts else ''
    cost = dict(looks=len(ts), image_tok=len(ts) * tok_img, label_tok=len(txt) // 3)
    return dict(L=L, cuts=C, ask=[(t, ask[t]) for t in A], tracks=tracks, timeline=out, cost=cost)

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('video'); p.add_argument('t0', type=float); p.add_argument('t1', type=float); p.add_argument('work')
    p.add_argument('--gap', type=float, default=4); p.add_argument('--looks', type=int, default=20); p.add_argument('--track', default='Vit'); a = p.parse_args()
    r = run(a.video, a.t0, a.t1, a.work, a.gap, a.looks, a.track)
    print('cuts', [round(c, 1) for c in r['cuts']]); print('cost', r['cost']); print('\n'.join(r['timeline'])); print('ASK', r['ask'] or 'nothing: done')
