"""Lucas's piano improv -> lofi track for the film. Everything is synthesised here (no samples).
notes.npy (found in the recording) -> his left-hand pulse becomes the grid -> electric piano, pad, sub, drums, rain, birds, wind.
  song(pre, gap, total): music for 0..pre, a tape stop into real silence, nothing during the demo, then a build and the beat coming back at pre+gap"""
import numpy as np
SR = 44100; STRIKE = 1.2; BEAT = .6; BAR = 2.4                                  # 100 bpm; he plays one left-hand chord every 2 beats
rng = np.random.default_rng(7); FILLED = []
hz = lambda m: 440 * 2 ** ((m - 69) / 12)


# ------------------------------------------------------------ his timing
def strikes(n):
    """times of the left-hand chords: the evenly spaced chain through the bass onsets"""
    t = np.arange(0, n[:, 1].max() + 1, .02); o = np.zeros(len(t))
    for r in n[n[:, 2] < 55]: o += r[3] * np.exp(-.5 * ((t - r[0]) / .035) ** 2)
    score = o.copy(); back = -np.ones(len(t), int)
    for i in range(40, len(t)):
        j = np.arange(max(0, i - 85), i - 42); v = score[j] - 3 * np.log((i - j) * .02 / STRIKE) ** 2 * 4
        if len(j) and v.max() > 0: k = v.argmax(); score[i] += v[k]; back[i] = j[k]
    i = int(score.argmax()); c = []
    while i >= 0: c.append(t[i]); i = back[i]
    return np.array(c[::-1])


def arrange(n):
    """[(start, length, pitch, loudness, hand)] on the grid; every chord starts at one moment"""
    n = n[np.argsort(n[:, 0])]
    drop = [any(abs(q[2] - r[2]) == 1 and abs(q[0] - r[0]) < .15 and q[3] > r[3] for q in n[(n[:, 0] > r[0] - .2) & (n[:, 0] < r[0] + .2)]) for r in n]
    n = n[~np.array(drop)]                                                      # a weak neighbour key at the same moment is a leak, not a note
    s = strikes(n); grid = np.arange(len(s)) * STRIKE
    warp = lambda x: np.interp(x, s, grid) + np.minimum(0, x - s[0]) + np.maximum(0, x - s[-1])
    groups = [[n[0]]]
    for r in n[1:]: groups[-1].append(r) if r[0] - groups[-1][0][0] < .13 else groups.append([r])
    out = []
    for g in groups:
        at = warp(np.average([r[0] for r in g], weights=[r[3] for r in g])); near = np.round(at / STRIKE) * STRIKE
        bass = any(r[2] < 55 for r in g)
        at = near if bass and abs(at - near) < .16 else np.round(at / (BEAT / 4)) * (BEAT / 4)
        if at < 0: continue
        for r in g:
            low = r[2] < 55; on = near if low and abs(at - near) <= .31 else at                     # the left hand belongs to its chord
            out.append((on, r[1] - r[0], r[2], r[3], 'L' if low else 'R'))
    best = {}
    for q in out:
        k = (round(q[0], 3), q[2]); best[k] = max(best.get(k, q), q, key=lambda z: z[3])
    have = {}
    for q in best.values():
        if q[4] == 'L': have.setdefault(round(q[0], 3), {})[q[2]] = q
    for at, c in have.items():                                                  # he plays Ab + Db together; if only one was found, put its partner back
        if abs(at / STRIKE - round(at / STRIKE)) < .01 and (44 in c) != (49 in c):
            q = c.get(44) or c.get(49); best[(at, 93 - q[2])] = (q[0], q[1], 93 - q[2], .8 * q[3], 'L'); FILLED.append(at)
    return sorted(best.values()), s


# ------------------------------------------------------------ sounds
def add(buf, x, at, gain=1., pan=0.):
    i = int(at * SR)
    if i < 0 or i >= len(buf): return
    x = x[:len(buf) - i]; buf[i:i + len(x), 0] += x * gain * np.cos((pan + 1) * np.pi / 4); buf[i:i + len(x), 1] += x * gain * np.sin((pan + 1) * np.pi / 4)


def lowpass(x, fc, order=2):
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR); g = 1 / np.sqrt(1 + (f / fc) ** (2 * order)); return np.fft.irfft(X * (g[:, None] if x.ndim == 2 else g), len(x), axis=0)


def highpass(x, fc): return x - lowpass(x, fc)


def keys(m, length, v):
    """electric piano: a sine whose own overtone is bent by a second sine; rings and fades by itself"""
    d = length + 1.6; t = np.arange(int(d * SR)) / SR; f = hz(m); w = 2 * np.pi * f * t
    tone = np.sin(w + (.9 + v) * np.exp(-t * 3.2) * np.sin(w)) + .25 * np.exp(-t * 9) * np.sin(7 * w) * (f < 900) + .3 * np.sin(2 * w) * np.exp(-t * 2)
    return tone * np.minimum(t / .006, 1) * np.exp(-t * (.55 + f / 1400)) * np.where(t > length, np.exp(-(t - length) * 2.6), 1) * np.clip((d - t) / .2, 0, 1)


def pad(m, d):
    t = np.arange(int((d + 1.2) * SR)) / SR; x = sum(np.sin(2 * np.pi * h * hz(m) * (1 + c) * t + h * c * 900) / h ** 1.6 for c in (-.003, .0007, .0034) for h in range(1, 7))
    return x * np.clip(t / .5, 0, 1) * np.clip((d + 1.2 - t) / 1.2, 0, 1)


def kick():
    t = np.arange(int(.35 * SR)) / SR; return np.sin(2 * np.pi * (48 * t + 5.5 * (1 - np.exp(-t * 32)))) * np.exp(-t * 11) + .15 * rng.standard_normal(len(t)) * np.exp(-t * 400)


def snare():
    t = np.arange(int(.3 * SR)) / SR; return .9 * lowpass(highpass(rng.standard_normal(len(t)), 900), 6500) * np.exp(-t * 17) + .5 * np.sin(2 * np.pi * 185 * t) * np.exp(-t * 26)


def hat(open_=False):
    t = np.arange(int((.28 if open_ else .07) * SR)) / SR; return highpass(rng.standard_normal(len(t)), 7000) * np.exp(-t * (13 if open_ else 65))


def bird():
    """a few quick sliding whistles"""
    out = np.zeros(int(1.3 * SR)); at = 0; base = rng.uniform(2300, 3900)
    for _ in range(rng.integers(2, 6)):
        d = rng.uniform(.06, .16); t = np.arange(int(d * SR)) / SR; f = base * rng.uniform(.9, 1.15) + rng.uniform(-900, 900) * t / d + 130 * np.sin(2 * np.pi * rng.uniform(22, 38) * t)
        i = int(at * SR); out[i:i + len(t)] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) ** 1.5; at += d + rng.uniform(.03, .11)
    return out


def nature(d):
    """rain, wind that swells, birds at random times"""
    n = int(d * SR); t = np.arange(n) / SR; out = np.zeros((n, 2))
    for c in (0, 1):
        w = rng.standard_normal(n); out[:, c] += .05 * highpass(lowpass(w, 5200), 500) + .5 * highpass(lowpass(w, 420), 120) * (.35 + .3 * np.sin(2 * np.pi * t / 13.7 + c) + .25 * np.sin(2 * np.pi * t / 5.9))
    for at in np.sort(rng.uniform(0, d, int(d * 9))):
        k = np.arange(int(.018 * SR)) / SR; add(out, np.sin(2 * np.pi * rng.uniform(1400, 4200) * k) * np.exp(-k * 320), at, rng.uniform(.02, .09), rng.uniform(-1, 1))
    at = 1.
    while at < d - 1.5: add(out, bird(), at, rng.uniform(.05, .13), rng.uniform(-.9, .9)); at += rng.uniform(2.2, 6.5)
    return out


def room(x, secs=2.2):
    n = int(secs * SR); ir = rng.standard_normal((n, 2)) * np.exp(-np.arange(n) / SR * 3.1)[:, None]; ir = lowpass(ir, 4200); ir /= np.sqrt((ir ** 2).sum(0)); L = len(x) + n
    return np.fft.irfft(np.fft.rfft(x, L, axis=0) * np.fft.rfft(ir, L, axis=0), L, axis=0)[:len(x)]


# ------------------------------------------------------------ the track
ROOTS = (37, 34, 29, 32)                                                       # Db, Bb, F, Ab: all fit under his Ab + Db left hand


def track(notes, a, b, drums, quiet):
    """bars a..b of the piece. drums(bar) -> 0 none, 1 hats and kick, 2 full; quiet(bar) -> no pad or sub"""
    d = (b - a) * BAR + 4; n = int(d * SR); ep, pd, sub, dr = (np.zeros((n, 2)) for _ in range(4)); duck = np.ones(n)
    left = sorted({q[0] for q in notes if q[4] == 'L'})
    for at, length, m, v, hand in notes:
        if not a * BAR <= at < b * BAR: continue
        later = [s for s in left if s > at + .3]; ring = max(length, min(later[0] - at, 1.5) if hand == 'L' and later else .75)      # nothing is cut short
        add(ep, keys(m, ring, min(v, 1)), at - a * BAR, (.5 if hand == 'L' else .62) * min(v, 1.2) ** .6, -.15 if hand == 'L' else np.clip((m - 66) / 30, -.5, .5))
    for bar in range(a, b):
        t0 = (bar - a) * BAR; root = ROOTS[bar % 4]
        if not quiet(bar):
            for m, p in ((56, -.6), (61, .5), (65, -.2), (root + 24 if root + 24 < 60 else root + 12, 0)): add(pd, pad(m, BAR), t0, .05, p)
            for s, e in ((0, 1.35), (1.5, .75)):
                t = np.arange(int(e * SR)) / SR; add(sub, np.tanh(1.6 * np.sin(2 * np.pi * hz(root) * t)) * np.minimum(t / .012, 1) * np.clip((e - t) / .12, 0, 1), t0 + s, .34)
        k = drums(bar)
        if k:
            hits = (0, 1.5) if bar % 2 else (0, 1.2, 1.65)
            for s in hits:
                add(dr, kick(), t0 + s, .95); i = int((t0 + s) * SR); u = np.arange(int(.32 * SR)) / SR; duck[i:i + len(u)] = np.minimum(duck[i:i + len(u)], (.45 + .55 * np.minimum(u / .3, 1))[:len(duck[i:i + len(u)])])
            for e in range(8): add(dr, hat(e == 7 and bar % 4 == 3), t0 + e * .3 + (.045 if e % 2 else 0), (.2 if e % 2 else .3) * rng.uniform(.8, 1.15), .35)
            if k == 2:
                for s in (.6, 1.8): add(dr, snare(), t0 + s + .012, .42)
                if bar % 4 == 3: [add(dr, snare(), t0 + s, g) for s, g in ((2.1, .16), (2.25, .24))]
    wow = np.arange(n) + 14 * np.sin(2 * np.pi * np.arange(n) / SR * .55) + 3 * np.sin(2 * np.pi * np.arange(n) / SR * 5.1)                 # a worn tape's slight wobble
    ep = np.stack([np.interp(wow + c * 18, np.arange(n), ep[:, c]) for c in (0, 1)], 1); ep = lowpass(ep, 5200)
    wet = ep + lowpass(pd, 1500); mix = (wet + .33 * room(wet) + sub) * duck[:, None] + dr + .1 * room(dr)
    pops = np.zeros((n, 2)); [add(pops, rng.standard_normal(40) * np.hanning(40), at, rng.uniform(.01, .05), rng.uniform(-1, 1)) for at in rng.uniform(0, d, int(d * 7))]
    return mix + pops


def song(pre=51, gap=22, total=158):
    notes, _ = arrange(np.load('notes.npy')); home = 49 * BAR; notes = [q for q in notes if q[0] < home] + [(q[0] + home, *q[1:]) for q in notes if q[0] < 9 * BAR]      # comes back to his opening at the end
    out = np.zeros((total * SR, 2)); cut = 21; end = int(np.ceil((total - pre - gap) / BAR))
    A = track(notes, 0, cut, lambda b: 0 if b < 2 else 1 if b < 4 else 0 if b in (12, 13) else 2, lambda b: b < 2)
    B = track(notes, cut, cut + end, lambda b: 0 if b >= cut + end - 4 or b in (cut + 11, cut + 12) else 2, lambda b: b >= cut + end - 2)
    nat = nature(total); loud = np.interp(np.arange(total * SR) / SR, [0, 1, 5, 9, 28, 30, 33, 35, pre + gap, 100, 103, 106, 108, total - 9, total - 6, total], [1.6, 1.6, 1.5, .8, .8, 1.5, 1.5, .8, .8, .8, 1.4, 1.4, .8, .8, 1.7, 1.7])
    nat = nat * loud[:, None] * .9
    # out: the tape slows to a stop over the last beat, then true silence until the demo
    stop, dead = cut * BAR - .75, cut * BAR + .12; i0, i1 = int(stop * SR), int(dead * SR); u = np.linspace(0, 1, i1 - i0)
    full = A[:i1 + SR] + nat[:i1 + SR]; pos = i0 + (u - u ** 2 / 2 * .97) * (i1 - i0); slow = np.stack([np.interp(pos, np.arange(len(full)), full[:, c]) for c in (0, 1)], 1) * np.clip((1 - u) / .06, 0, 1)[:, None]
    out[:i0] = full[:i0]; out[i0:i1] = slow
    j = int((pre + gap) * SR); m = min(len(B), len(out) - j); out[j:j + m] += B[:m]; out[j:] += nat[j:]
    # in: a rising sweep over the demo's last 1.2 s, landing on the first beat with a crash
    n = int(1.2 * SR); t = np.linspace(0, 1, n); noise = rng.standard_normal((n, 2)); rise = highpass(noise, 2500) * (t ** 3)[:, None] * .16 + lowpass(noise, 900) * (t ** 2)[:, None] * .1
    t2 = np.arange(int(2.6 * SR)) / SR; crash = highpass(rng.standard_normal((len(t2), 2)), 4500) * np.exp(-t2 * 2.1)[:, None] * .22
    out /= np.sqrt((out[int(10 * SR):int(48 * SR)] ** 2).mean()); out *= .125
    out[j - n:j] += rise; out[j:j + len(crash)] += crash
    T = np.arange(len(out)) / SR; out *= np.interp(T, [0, .5, total - 3.5, total], [0, 1, 1, 0])[:, None]
    return np.tanh(out * 1.25) / 1.25


if __name__ == '__main__':
    import soundfile as sf
    raw = np.load('notes.npy'); notes, s = arrange(raw); d = np.diff(s)
    near = np.array([np.abs(raw[raw[:, 2] < 55][:, 0] - q).min() for q in s])
    print(len(s), 'left-hand chords, spacing', np.median(d).round(2), 's; on a real bass note:', f'{100 * (near < .1).mean():.0f}%', '| notes kept', len(notes), 'of', len(raw))
    print('chord partners put back:', len(FILLED)); L = {}; [L.setdefault(round(q[0], 3), []).append(int(q[2])) for q in notes if q[4] == 'L']
    print('closest two different note starts:', min(np.diff(sorted({round(q[0], 3) for q in notes}))).round(3), 's | common left hands', sorted({tuple(sorted(v)): sum(tuple(sorted(w)) == tuple(sorted(v)) for w in L.values()) for v in L.values()}.items(), key=lambda z: -z[1])[:6])
    x = song(); sf.write('song.wav', x, SR); np.save('song.npy', x.astype(np.float32))
    w = SR // 20; r = 20 * np.log10(np.sqrt((x[:len(x) // w * w].reshape(-1, w, 2) ** 2).mean((1, 2))) + 1e-9); q = np.where(r < -50)[0] / 20
    print('silent moments (s):', (q.min(), q.max()) if len(q) else None, 'outside the demo:', [float(v) for v in q if not 50.4 <= v < 73 and .1 < v < 156.5], '| peak', abs(x).max().round(2))
    print('level per 5 s', [round(float(20 * np.log10(np.sqrt((x[i:i + 5 * SR] ** 2).mean()) + 1e-9))) for i in range(0, len(x), 5 * SR)])
