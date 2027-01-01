"""VPU6, step 2: WHEN to take the pictures. Same number of pictures, chosen three ways; how much of the video do they miss?

A moment is SEEN if some chosen picture within 3 s looks like it: no part is outside the colours near that spot there (see.py's law).
  even      VPU5's rule (pack.py)
  event     one picture just after each surprise (events.txt), the rest spread evenly
  cover     add the moment that shows most unseen screen, again and again (looks at every moment)
  search    the same goal, but KR-UCT opens only some moments, led by surprise
Judge (not what is optimised): a different measure, on moments that were never candidates: best-shift grey difference at 120x68.
"""
import glob, os, sys, time
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [f'{HERE}/../../vpu-public/vpu', f'{HERE}/../attention', HERE]
import pack, see
from looks import clips
from vpu_attention.searcher import AttentionSearcher, Config, Item
RATE, SPAN, NEAR = 6, 3.0, 2        # candidate moments a second; seconds a picture can stand for; colour neighbourhood (pixels of 80x45)

def load(path):
    T, F, fps = see.load(path, 0, 1e9); return T, F, fps

def distances(G):
    """D[i, j] = share of picture i that picture j does not show (only |i-j| <= SPAN)"""
    n, k, r = len(G), np.ones((2*NEAR+1,)*2, np.uint8), int(SPAN*RATE)
    hi = [cv2.dilate(g, k) for g in G]; lo = [cv2.erode(g, k) for g in G]
    D = np.ones((n, n), np.float32)
    for i in range(n):
        for j in range(max(0, i-r), min(n, i+r+1)):
            D[i, j] = (cv2.max(cv2.subtract(G[i], hi[j]), cv2.subtract(lo[j], G[i])).max(2) > see.NEW).mean() if i != j else 0
    return D

def even(n, count): return sorted({round(i*(n-1)/max(1, count-1)) for i in range(count)})

def event(t, times, count):
    S = []
    for e in times:
        i = int(np.searchsorted(t, e + .2))
        if i < len(t) and (not S or i - S[-1] >= 2): S.append(i)
    S = [S[k] for k in even(len(S), count)] if len(S) > count else S
    while len(S) < min(count, len(t)):                      # fill the widest gap
        g = sorted(set([-1] + S + [len(t)])); w = np.diff(g); a = int(w.argmax()); S.append((g[a] + g[a+1])//2); S = sorted(set(S))
        if w.max() <= 1: break
    return S

def cover(D, count, first=()):
    S = list(first); left = D[:, S].min(1) if S else np.ones(len(D))
    count -= len(S)
    for _ in range(count):
        gain = np.maximum(left[:, None] - D, 0).sum(0); gain[S] = -1
        j = int(gain.argmax()); S.append(j); left = np.minimum(left, D[:, j])
    return sorted(S)

def search(D, surprise, count, looks, cfg):
    """KR-UCT over moments: opening moment j tells how much unseen screen it shows. Opened moments only are compared."""
    n = len(D); s = AttentionSearcher([Item(i, (i/RATE, 0)) for i in range(n)], cfg)
    s.begin_frame(surprise, looks); opened = even(n, count//2)
    for o in opened: s.looked[o] = True
    for _ in range(looks - len(opened)):
        a = s.next_look()
        if a is None: break
        s.report(a, float(D[a, opened].min())); opened.append(a)
    o = np.array(sorted(opened)); w = np.gradient(o.astype(float)); sub = D[np.ix_(o, o)]
    left, S = np.ones(len(o)), []
    for _ in range(min(count, len(o))):
        gain = (np.maximum(left[:, None] - sub, 0) * w[:, None]).sum(0); gain[S] = -1
        j = int(gain.argmax()); S.append(j); left = np.minimum(left, sub[:, j])
    return sorted(o[S].tolist())

def judge(Jt, J, t, A, S):
    """for each judged moment, grey difference (0-255) to the most similar chosen picture within SPAN, allowing a shift"""
    out = []
    for x, f in zip(Jt, J):
        near = [k for k in S if abs(t[k]-x) <= SPAN] or [min(S, key=lambda k: abs(t[k]-x))]
        out.append(min(np.sqrt(cv2.matchTemplate(A[k], f[6:-6, 10:-10], cv2.TM_SQDIFF).min() / f[6:-6, 10:-10].size) for k in near))
    return np.array(out)

if __name__ == '__main__':
    rows, picks = {}, {}; t0 = time.time()
    for name, path in clips().items():
        clip = f'{HERE}/../footage/test23/c{name[3:]}' if name[:2] == '23' else None
        T, F, fps = load(path); step = max(1, round(fps/RATE)); c = np.arange(0, len(T), step); m = np.arange(step//2, len(T), step*2)
        t = T[c]; G = [cv2.resize(F[i], (80, 45), interpolation=3) for i in c]; D = distances(G)
        ev = [e['t'] for e in see.find(path)]
        new = see.novelty(F, fps)[0]; s_all = (new > see.NEW).mean((1, 2)); surprise = np.array([s_all[i:i+step].max() for i in c])
        A = [cv2.resize(cv2.cvtColor(F[i], 6), (120, 68), interpolation=3) for i in c]; J = [cv2.resize(cv2.cvtColor(F[i], 6), (120, 68), interpolation=3) for i in m]
        n, count = len(t), 55; cfg = Config(C=.01, ell=.35, stat_decay=1.)
        P = {'even': even(n, count), 'event': event(t, ev, count), 'cover': cover(D, count),
             'search 25%': search(D, surprise, count, n//4, cfg), 'search 50%': search(D, surprise, count, n//2, cfg),
             'top surprise': sorted(np.argsort(-surprise)[:count].tolist())}
        picks[name] = {k: [round(float(t[i]), 2) for i in v] for k, v in P.items()}
        for k, S in P.items():
            j = judge(T[m], J, t, A, S); rows.setdefault(k, []).append((j.mean(), (j > 30).mean(), D[:, S].min(1).mean()))
        print(f'{name} {len(ev)} surprises  ' + '  '.join(f'{k} {100*v[-1][1]:.0f}%' for k, v in rows.items()) + f'   ({time.time()-t0:.0f} s)', flush=True)
    import json; json.dump(picks, open(f'{HERE}/picks.json', 'w'))
    E = np.array(rows['even'])
    for k, v in rows.items():
        v = np.array(v); d = 100*(v[:, 1]-E[:, 1])
        print(f'{k:13} missed moments {100*v[:,1].mean():5.1f}%  vs even {d.mean():+5.1f} +- {d.std(ddof=1)/len(d)**.5:.1f}, fewer on {(d<0).sum()}, more on {(d>0).sum()} of {len(d)}   avg diff {v[:,0].mean():.1f}  own measure {100*v[:,2].mean():.1f}%')
