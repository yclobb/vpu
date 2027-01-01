"""Gemini's suggestion (pasted by Lucas), as written: state vector every 0.1 s [E_low, E_mid, E_high, onset density, roughness],
score = |mean post (t..t+1.5) - mean pre (t-1.5..t-0.1)| x max(rms, sub ratio, roughness) of post, x (0.5 + 0.5 beat pulse)."""
import numpy as np, hear as H
def drops(x, beats=None, gap=8.0):
    S, f = H.spec(x); st = int(.1 * H.FPS); n = len(S) // st; P = S ** 2
    band = lambda a, b: np.array([P[i * st:(i + 1) * st, (f >= a) & (f < b)].sum(1).mean() for i in range(n)])
    lo, mi, hi = band(20, 250), band(250, 4000), band(4000, 11000); o = H.flux(S, f); dens = np.array([(o[i * st:(i + 1) * st] > 1.5).mean() for i in range(n)])
    m = (f > 250) & (f < 4000); rough = np.array([np.exp(np.log(P[i * st:(i + 1) * st, m].mean(0) + 1e-12).mean()) / (P[i * st:(i + 1) * st, m].mean() + 1e-12) for i in range(n)])  # spectral flatness = noisy/rough
    db = lambda e: 10 * np.log10(e + 1e-12); V = np.stack([db(lo), db(mi), db(hi), dens * 20, rough * 20], 1); V = (V - V.mean(0)) / (V.std(0) + 1e-9)
    rms = db(lo + mi + hi); rn = np.clip((rms - np.percentile(rms, 5)) / (np.percentile(rms, 95) - np.percentile(rms, 5) + 1e-9), 0, 1)
    sub = np.clip(lo / (lo + mi + hi + 1e-12), 0, 1); rg = np.clip(rough / (np.percentile(rough, 95) + 1e-9), 0, 1)
    B = np.zeros(n)
    if beats is not None:
        for b in beats: i = int(round(b * 10)); B[max(0, i - 1):i + 2] = 1
    D = np.zeros(n)
    for i in range(15, n - 15):
        pre, post = V[i - 15:i - 1].mean(0), V[i:i + 15].mean(0); w = max(rn[i:i + 15].mean(), sub[i:i + 15].mean(), rg[i:i + 15].mean())
        D[i] = np.linalg.norm(post - pre) * w * (.5 + .5 * B[i])
    thr = np.median(D) + 4 * np.median(np.abs(D - np.median(D))); out = []
    for i in np.argsort(-D):
        if D[i] < thr: break
        if all(abs(i / 10 - t) >= gap for t in out): out.append(i / 10)
    return sorted(out)
