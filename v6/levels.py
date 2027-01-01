"""Sound level against THIS clip's own usual level: dips and steps, overall and per band.
One rule for every clip, nothing tuned to any quiz: dip = >= max(6 dB, 3 MAD) under the clip's median for >= 0.3 s;
step = the median of the next 4 s differs from the last 4 s by >= 4 dB (bands: >= 6 dB)."""
import sys, numpy as np
sys.path.insert(0, 'C:/Users/liu98/Documents/vpu-public/vpu'); import hear

def _db(e): return 10*np.log10(np.maximum(e, 1e-10))
def _steps(L, rate, thr, top, w=4):
    k = int(w*rate); out = []
    for i in range(k, len(L)-k, max(1, int(rate/2))):
        out.append((abs(np.median(L[i:i+k])-np.median(L[i-k:i])), i, np.median(L[i:i+k])-np.median(L[i-k:i])))
    out.sort(reverse=True); keep = []
    for a, i, d in out:
        if a < thr or len(keep) >= top: break
        if all(abs(i-j) >= int(6*rate) for _, j, _ in keep): keep.append((a, i, d))
    return sorted((i/rate, d) for _, i, d in keep)

def notes(path):
    import os
    w = path[:-4]+'.webm'; x = hear.load(w if os.path.exists(w) else path); S, f = hear.spec(x); rate = hear.SR/hear.HOP   # 86.13 frames/s, exact
    B = {k: _db(v) for k, v in hear.band(S, f).items()}; L = _db((S**2).sum(1))
    sm = lambda v, s=3: np.array([np.median(v[max(0, i-s):i+s+1]) for i in range(len(v))])
    r10 = max(1, int(rate//10)); L10 = sm(L[::r10]); R = rate/r10                    # 10.77/s, NOT 10 (bug 2026-12-18: times were 7.7% late)                    # 10 values a second, 0.7 s median
    med = np.median(L10); mad = np.median(abs(L10-med)); thr = med - max(6, 3*mad)
    dips, i = [], 0
    while i < len(L10):
        if L10[i] < thr:
            j = i
            while j < len(L10) and L10[j] < thr: j += 1
            if j-i >= .3*R: dips.append((L10[i:j].min()-med, i/R, j/R))
            i = j
        else: i += 1
    lines = [f'SOUND LEVEL against this clip\'s usual level (dB below/above its median; one rule for every clip):']
    if dips:
        dips.sort(); q = dips[0]
        lines += [f'{a:.1f}-{b:.1f} dip {d:+.0f} dB' + (' (quietest of the clip)' if (d, a, b) == q else '') for d, a, b in sorted(dips[:5], key=lambda z: z[1])]
    else: lines.append('no dip of 6 dB or more')
    lines += [f'{t:.0f} level steps {d:+.0f} dB (next 4 s vs last 4 s)' for t, d in _steps(L10, R, 4, 4)]
    for k, v in B.items():
        lines += [f'{t:.0f} {k} band steps {d:+.0f} dB' for t, d in _steps(sm(_db(np.convolve(10**(v/10), np.ones(r10)/r10, 'same'))[::r10]), R, 6, 2)]
    return '\n'.join(lines) + '\n'

if __name__ == '__main__':
    from looks import clips
    for k in sys.argv[1:]: print(k); print(notes(clips()[k]))
