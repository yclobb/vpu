"""VL layer `art changed`: the LOOK of the picture (its colours, light and how busy/what direction its lines are) is different from a few
seconds ago and stays so, even when it came in slowly or scrolled in. Says what changed. sudden.py can't: it compares moments 0.27 s apart.
OpenCV histograms, Hellinger distance; no game rules.   python art.py VIDEO T0 T1"""
import sys, cv2, numpy as np, sudden as S
BEFORE, GAP = 2.0, .5                                                        # compares the 2 s before with the 2 s after, leaving out the second around the change

def looks(F):
    """one row per picture: colours of the whole and of the top / middle / bottom third (so two halves swapping colours counts), and its lines"""
    R = []
    for f in F:
        lab = cv2.cvtColor(f, cv2.COLOR_BGR2LAB); g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY); h = len(f); o = []
        for p in (lab, lab[:h // 3], lab[h // 3:2 * h // 3], lab[2 * h // 3:]):
            q = cv2.GaussianBlur(cv2.calcHist([p], [0, 1, 2], None, [6, 12, 12], [0, 256, 64, 192, 64, 192]).reshape(6, 144), (1, 3), 0).ravel(); o.append(q / q.sum())
        x, y = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1); m, a = cv2.cartToPolar(x, y); q = np.histogram2d(np.log2(m.ravel() + 8), (a.ravel() % np.pi), [6, 6], [[3, 11], [0, np.pi]])[0].ravel(); o.append(q / q.sum())
        R.append(np.concatenate(o))
    return np.array(R, np.float32)
CUT = np.cumsum([864] * 4)
def apart(a, b):
    """Hellinger distance per part -> (colour: the most changed of whole/top/middle/bottom, lines)"""
    d = [np.sqrt(max(0, 1 - np.sqrt(p * q).sum())) for p, q in zip(np.split(a, CUT), np.split(b, CUT))]; return max(d[:4]), d[4]

def score(T, R):
    """how different after is from before, over how much the look wanders anyway inside each of the two sides"""
    out = np.zeros((len(T), 2))
    for i, t in enumerate(T):
        a, b = np.searchsorted(T, [t - GAP - BEFORE, t - GAP]); c, d = np.searchsorted(T, [t + GAP, t + GAP + BEFORE])
        if T[0] > t - GAP - BEFORE + .3 or T[-1] < t + GAP + BEFORE - .3 or b - a < 4 or d - c < 4: continue
        A, B = R[a:b], R[c:d]; w = max(max(apart(X[:len(X) // 2].mean(0), X[len(X) // 2:].mean(0))) for X in (A, B)); z = max(apart(A.mean(0), B.mean(0))); out[i] = z, z / max(w, .1)
    return out

def changes(T, F, least=.45, times=1.5):
    """look at 5 pictures a second"""
    k = np.unique(np.searchsorted(T, np.arange(T[0], T[-1], .2)).clip(0, len(T) - 1)); T, F = T[k], F[k]; R = looks(F); s = score(T, R); v = s[:, 0] * (s[:, 1] >= times); E = []
    for i in np.argsort(-v):
        if v[i] < least: break
        if all(abs(T[i] - e['t']) > BEFORE for e in E): E.append(dict(t=float(T[i]), share=float(v[i]), what=what(F[(T > T[i] - GAP - BEFORE) & (T < T[i] - GAP)], F[(T > T[i] + GAP) & (T < T[i] + GAP + BEFORE)])))
    return sorted(E, key=lambda e: e['t'])

def main_colour(P):
    q = cv2.cvtColor(P.reshape(-1, 1, 3), cv2.COLOR_BGR2HSV)[:, 0].astype(int); bright = q[:, 2] >= 50; n = {}
    if bright.mean() < .15: return 'black'
    for c in P.reshape(-1, 3)[bright][::37]: k = S.colour(c); n[k] = n.get(k, 0) + 1
    return max(n, key=n.get)
def what(A, B):
    o = []; h = A.shape[1]; whole = main_colour(A), main_colour(B); two = [(main_colour(X[:, :h // 2]), main_colour(X[:, h // 2:])) for X in (A, B)]
    if two[0] != two[1] and (two[0][0] != two[0][1] or two[1][0] != two[1][1]): o.append(f'top {two[0][0]} -> {two[1][0]}, bottom {two[0][1]} -> {two[1][1]}')
    elif whole[0] != whole[1]: o.append(f'{whole[0]} -> {whole[1]}')
    a, b = A.mean(), B.mean(); o += ['brighter'] if b > a * 1.4 + 5 else ['darker'] if a > b * 1.4 + 5 else []
    e = [np.mean([cv2.Canny(f, 60, 150).mean() for f in X]) for X in (A, B)]; o += ['busier'] if e[1] > e[0] * 1.5 + 2 else ['plainer'] if e[0] > e[1] * 1.5 + 2 else []
    return ', '.join(o) or 'different shapes or shades'

if __name__ == '__main__':
    T, F, fps = S.small(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]))
    for e in changes(T, F): print(f"{e['t']:.1f} art changed: {e['what']}  ({e['share']:.2f})")
