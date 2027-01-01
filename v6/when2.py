"""Controls for when.py: is it the search, or just opening half the moments?  And: how much do more, smaller pictures buy?
Constants for the search are tuned on test23 only, judged on test22."""
from when import *
import itertools
def from_opened(D, opened, count):
    o = np.array(sorted(opened)); w = np.gradient(o.astype(float)); sub = D[np.ix_(o, o)]; left, S = np.ones(len(o)), []
    for _ in range(min(count, len(o))):
        gain = (np.maximum(left[:, None]-sub, 0)*w[:, None]).sum(0); gain[S] = -1; j = int(gain.argmax()); S.append(j); left = np.minimum(left, sub[:, j])
    return sorted(o[S].tolist())
def greedy_open(D, s, looks, count):
    o = even(len(D), count//2); rest = [i for i in np.argsort(-s) if i not in set(o)]; return o + rest[:looks-len(o)]
if __name__ == '__main__':
    W = {}
    for name, path in clips().items():
        T, F, fps = load(path); step = max(1, round(fps/RATE)); c = np.arange(0, len(T), step); m = np.arange(step//2, len(T), step*2)
        G = [cv2.resize(F[i], (80, 45), interpolation=3) for i in c]; gr = lambda i: cv2.resize(cv2.cvtColor(F[i], 6), (120, 68), interpolation=3)
        new = (see.novelty(F, fps)[0] > see.NEW).mean((1, 2))
        W[name] = (distances(G), np.array([new[i:i+step].max() for i in c]), T[c], [gr(i) for i in c], T[m], [gr(i) for i in m])
    miss = lambda k, S: 100*(judge(W[k][4], W[k][5], W[k][2], W[k][3], S) > 30).mean()
    tune = [k for k in W if k[:2] == '23']; test = [k for k in W if k[:2] == '22']
    own = lambda k, S: 100*W[k][0][:, S].min(1).mean()
    def tuned(frac, sharing):
        g = [(np.mean([own(k, search(W[k][0], W[k][1], 55, int(len(W[k][0])*frac), Config(C=C, ell=l, stat_decay=1., use_sharing=sharing))) for k in tune]), C, l)
             for C in (0., .003, .03, .1) for l in ((.2, .35, .7) if sharing else (.35,))]
        return min(g)[1:]
    for frac in (.25, .33, .5):
        a, b = tuned(frac, True), tuned(frac, False); L = lambda k: int(len(W[k][0])*frac); R = {}
        for k in test:
            D, s = W[k][:2]
            for nm, S in (('KR-UCT', search(D, s, 55, L(k), Config(C=a[0], ell=a[1], stat_decay=1.))),
                          ('no sharing', search(D, s, 55, L(k), Config(C=b[0], ell=b[1], stat_decay=1., use_sharing=False))),
                          ('surprise order', from_opened(D, greedy_open(D, s, L(k), 55), 55)), ('evenly opened', from_opened(D, even(len(D), L(k)), 55))):
                R.setdefault(nm, []).append((miss(k, S), own(k, S)))
        K = np.array(R['KR-UCT']); print(f'open {frac:.0%} (C {a[0]}, ell {a[1]}): ' + '  '.join(f'{n} {np.mean(v,0)[0]:.1f}/{np.mean(v,0)[1]:.2f}' for n, v in R.items()) + '   (missed % / own measure)')
        for n, v in R.items():
            if n != 'KR-UCT':
                d = np.array(v)-K; print(f'     {n} minus KR-UCT: missed {d[:,0].mean():+.1f} +- {d[:,0].std(ddof=1)/15**.5:.1f}, own {d[:,1].mean():+.2f} +- {d[:,1].std(ddof=1)/15**.5:.2f}')
    for count in (40, 55, 80, 110, 150):
        e = np.array([miss(k, even(len(W[k][0]), count)) for k in test]); v = np.array([miss(k, cover(W[k][0], count)) for k in test])
        print(f'{count} pictures: even {e.mean():.1f}%  cover {v.mean():.1f}%  gain {(e-v).mean():+.1f} +- {(e-v).std(ddof=1)/15**.5:.1f}')
    # real questions VPU lost: is the moment in the key on any picture?
    print('key moments, distance (s) to nearest picture inside the window, or MISS')
    for k, lab, a, b in (('22-11', '6th place', 4.25, 4.8), ('22-11', '1st flash', 17.3, 17.8), ('22-11', '1st again', 51.5, 53.5), ('22-13', 'red circle', 72.5, 74.)):
        D, s, t = W[k][:3]
        for count in (55, 110):
            print(f'  {lab:11} {count}: ' + '  '.join(f"{n} {sum(a <= t[i] <= b for i in S)}" for n, S in (('even', even(len(D), count)), ('cover', cover(D, count)), ('KR 50%', search(D, s, count, max(count, len(D)//2), Config(C=.003, ell=.35, stat_decay=1.))))))
