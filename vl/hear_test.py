"""Exact answers: synthesize songs with random tempo, key and section plan (intro, build, drop, break, drop), then score hear.py."""
import numpy as np, hear as H
SR = H.SR
def tone(fr, d, kind='saw', vol=.2):
    t = np.arange(int(d * SR)) / SR
    w = 2 * (t * fr % 1) - 1 if kind == 'saw' else np.sin(2 * np.pi * fr * t) if kind == 'sine' else np.sign(np.sin(2 * np.pi * fr * t))
    return w * vol * np.exp(-t * (3 if kind != 'sine' else 1.5))
def song(rng, style='loud'):
    bpm = float(rng.uniform(80, 180)); root = int(rng.integers(12)); minor = bool(rng.integers(2)); b = 60 / bpm; bar = 4 * b
    scale = np.array([0, 2, 3, 5, 7, 8, 10] if minor else [0, 2, 4, 5, 7, 9, 11]); prog = [0, 5, 3, 4] if minor else [0, 4, 5, 3]
    plan = [('quiet', 8), ('build', 4), ('drop', 8), ('break', 4), ('build', 2), ('drop', 8)]; T = sum(n for _, n in plan) * bar + 1; x = np.zeros(int(T * SR)); t = 0; truth = []
    nf = lambda deg, oc: 440 * 2 ** ((root + scale[deg % 7] + 12 * (oc + deg // 7) - 9 - 12) / 12)
    def add(s, at): i = int(at * SR); x[i:i + len(s)] += s[:len(x) - i]
    for kind, n in plan:
        truth.append((t, kind))
        for k in range(n):
            ch = prog[k % 4]; a = t + k * bar
            for d in (0, 2, 4): add(tone(nf(ch + d, 1), bar, 'sine', .05 if kind != 'drop' else .04), a)
            if kind == 'build':
                for q in range(4 * (1 + k)): add(rng.normal(0, .15, int(.05 * SR)) * np.exp(-np.arange(int(.05 * SR)) / 300), a + q * bar / (4 * (1 + k)))
            if kind in ('drop', 'break'):
                for q in range(4):
                    if kind == 'drop' and not (style == 'half' and q % 2): add(tone(55 * np.exp(-np.arange(int(.15 * SR)) / SR * 30), .15, 'sine', .9) if False else np.sin(2 * np.pi * np.cumsum(55 + 150 * np.exp(-np.arange(int(.15 * SR)) / SR * 40)) / SR) * .8 * np.exp(-np.arange(int(.15 * SR)) / SR * 15), a + q * b)
                    add(rng.normal(0, .06, int(.03 * SR)) * np.exp(-np.arange(int(.03 * SR)) / 200), a + q * b + b / 2)
                if kind == 'drop' and style != 'sub':
                    for q in range(8): add(tone(nf(ch + [0, 2, 4, 2, 0, 4, 2, 0][q], 2), b / 2, 'saw', .12), a + q * b / 2)
                    for q in range(4): add(tone(nf(ch, -1), b, 'square', .25), a + q * b)
                    if k == 0: add(rng.normal(0, .3, int(1.2 * SR)) * np.exp(-np.arange(int(1.2 * SR)) / SR * 3), a)
        if style == 'gap' and kind == 'build': x[int((t + n * bar - b) * SR):int((t + n * bar) * SR)] = 0
        t += n * bar
    return x / np.abs(x).max() * .9, bpm, f"{H.NOTES[root]} {'minor' if minor else 'major'}", truth, b
if __name__ == '__main__':
    R = []
    for s in range(12):
        x, bpm, k, truth, b = song(np.random.default_rng(s)); r = H.listen(x); B = r['beats']
        tb = np.arange(0, len(x) / SR, b); near = [np.abs(B - u).min() <= .07 for u in tb[(tb > truth[1][0])]] if len(B) else [0]
        ratio = r['bpm'] / bpm; okb = abs(ratio - 1) < .02; octb = any(abs(ratio - m) < .02 for m in (.5, 2, 2 / 3, 1.5))
        drops = [t for t, kd in truth if kd == 'drop']; found = [q['t0'] for q in r['sections'] if q['kind'] == 'drop']
        dh = [any(abs(f - d) <= 4 * b for f in found) for d in drops]; extra = sum(all(abs(f - d) > 4 * b for d in drops) for f in found)
        R.append((okb, octb, np.mean(near), r['key'] == k, np.mean(dh), extra))
        print(f"true {bpm:5.1f} {k:9s} | got {r['bpm']:5.1f} {r['key']:9s} | beats {np.mean(near) * 100:3.0f}% | drops {sum(dh)}/{len(drops)} +{extra} extra | {[q['kind'][0] for q in r['sections']]}")
    R = np.array(R, float); print(f"\ntempo right {R[:, 0].mean() * 100:.0f}% (+ octave/third errors {R[:, 1].mean() * 100:.0f}%), beats on time {R[:, 2].mean() * 100:.0f}%, key right {R[:, 3].mean() * 100:.0f}%, drops found {R[:, 4].mean() * 100:.0f}%, extra drops {R[:, 5].sum():.0f}")
