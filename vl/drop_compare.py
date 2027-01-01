import numpy as np, hear as H, hear_test as T, drop_univ as G
A = '/c/Users/liu98/AppData/Roaming/Cakewalk/Next/ProjectsCache/Audio/'.replace('/c/', 'C:/')
R = {'mine': {}, 'gemini': {}}
for style in ('loud', 'sub', 'half', 'gap'):
    for s in range(6):
        x, bpm, k, truth, b = T.song(np.random.default_rng(s), style); r = H.listen(x); drops = [t for t, kd in truth if kd == 'drop']; other = [t for t, kd in truth if kd != 'drop'][1:]
        for name, found in (('mine', [q['t0'] for q in r['sections'] if q['kind'] == 'drop']), ('gemini', G.drops(x, r['beats']))):
            hit = [any(abs(f - d) <= 1.5 * 4 * b / 4 + .5 for f in found) for d in drops]; extra = sum(all(abs(f - d) > 4 * b for d in drops) for f in found)
            R[name].setdefault(style, []).append((np.mean(hit), extra, np.mean([min(abs(np.array(found) - d)) for d in drops]) if found else 9))
for name, D in R.items():
    print(name, ' | '.join(f"{st}: found {np.mean([a for a, _, _ in v]) * 100:.0f}%, extra {sum(e for _, e, _ in v)}, off {np.median([c for _, _, c in v]):.2f}s" for st, v in D.items()))
for f, true in (('Blast Processing-131abd000657474e8ece7b03706f4660.wav', 14.5), ('Intercept 2-77081e3b31764dffa0d838e90aa6767c.wav', 14.4)):
    x = H.load(A + f); r = H.listen(x); print(f[:16], 'true first drop', true, '| mine', [round(q['t0'], 1) for q in r['sections'] if q['kind'] == 'drop'][:6], '| gemini', [round(t, 1) for t in G.drops(x, r['beats'])][:8])
