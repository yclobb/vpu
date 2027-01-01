"""replay a video through live.py's loop offline (12 fps, KEEP s window, pass every .25 s); delay = when told - when it happened; match vs whole-video events"""
import sys, numpy as np, cv2, sudden as S
def load(p, t0, t1):
    c = cv2.VideoCapture(p); vf = c.get(5); c.set(1, round(t0 * vf)); T = []; F = []; k = 0; step = vf / 12
    while True:
        ok, f = c.read()
        if not ok or k / vf > t1 - t0: break
        if k >= len(T) * step: T.append(t0 + k / vf); F.append(cv2.resize(f, (S.W, S.H), interpolation=cv2.INTER_AREA))
        k += 1
    return np.array(T), np.array(F)
def sim(T, F, keep=3.0, lag=.35, rule=None):
    done = T[0]; out = []
    for now in np.arange(T[0] + 1, T[-1], .25):
        m = (T <= now) & (T >= now - keep); t, f = T[m], F[m]
        if len(t) < 10: continue
        for e in (rule or S.events)(t, f, 12):
            if done + .15 < e['t'] <= t[-1] - lag: done = e['t']; out.append((e['t'], now + .1 - e['t'], e['kind']))
    return out
if __name__ == '__main__':
    p, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); T, F = load(p, a, b); full = [e['t'] for e in S.events(T, F, 12)]
    o = sim(T, F); d = np.array([x[1] for x in o]); real = [min(abs(np.array(full) - x[0])) < .2 if full else False for x in o]
    print(f'{p}: full {len(full)} live {len(o)} delay mean {d.mean():.2f} p90 {np.percentile(d,90):.2f} max {d.max():.2f}')
    print(' late(>2s):', [(round(x[0],1), round(x[1],1), x[2], r) for x, r in zip(o, real) if x[1] > 2])
    print(' matched in whole-video run: late', np.mean([r for x, r in zip(o, real) if x[1] > 2] or [np.nan]), ' on-time', np.mean([r for x, r in zip(o, real) if x[1] <= 2] or [np.nan]))
