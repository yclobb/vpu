import json, numpy as np
from collections import defaultdict
BT = 'C:/Users/liu98/Documents/vpu-public/blind_tests'
S = json.load(open('SECRET.json')); G = json.load(open('gmap_SECRET.json')); out = {o['id']: o['marks'] for o in json.load(open('grade_out.json', encoding='utf-8'))}
t24 = {o['id']: o['marks'] for o in json.load(open('../test30/grade_out.json', encoding='utf-8'))}; G24 = json.load(open('../test30/gmap_SECRET.json'))
tot = defaultdict(lambda: defaultdict(float)); clip = defaultdict(lambda: defaultdict(float)); before = defaultdict(float)
for c, n in S['clips'].items():
    t, k = n.split('-'); qs = json.load(open(f'{BT}/test{t}/c{k}.json', encoding='utf-8'))
    for i, q in enumerate(qs):
        iid = f'{c}-q{i+1}'; m = {G[iid][l]: float(v) for l, v in out[iid].items()}; m24 = {G24[iid][l]: float(v) for l, v in t24[iid].items()}
        for kind in ('ALL', 'SOUND' if q['type'] == 'SOUND' else 'NOT SOUND'):
            for p, v in m.items(): tot[p][kind] += v
        for p, v in m.items(): clip[n][p] += v
        [before.__setitem__(p, before[p] + m24[p]) for p in ('PLAIN', 'X', 'W', 'U', 'V')]
for p, nm in (('PLAIN', 'plain 3000'), ('X', 'VPU6 3000'), ('W', 'VPU6 fixed'), ('U', 'VPU6 bursts'), ('V', 'speech+cam'), ('C', 'camera only')): print(f"{nm:11} all {tot[p]['ALL']:g}  sound {tot[p]['SOUND']:g}/23  not sound {tot[p]['NOT SOUND']:g}/115")
print('drift: test28 marks -> now', {p: (before[p], tot[p]['ALL']) for p in before})
for a, b in (('C', 'PLAIN'), ('C', 'W'), ('C', 'V')):
    d = np.array([clip[c][a] - clip[c][b] for c in clip]); print(f'{a} minus {b}: {d.sum():+g} ({d.mean():+.2f} +- {d.std(ddof=1)/23**.5:.2f}/clip, better {(d>0).sum()}, worse {(d<0).sum()})')
typ = defaultdict(lambda: defaultdict(float))
for c, n in S['clips'].items():
    t, k = n.split('-'); qs = json.load(open(f'{BT}/test{t}/c{k}.json', encoding='utf-8'))
    for i, q in enumerate(qs):
        iid = f'{c}-q{i+1}'
        for l, v in out[iid].items(): typ[q['type']][G[iid][l]] += float(v)
print('by type:', {k: dict(v) for k, v in typ.items()})
lost = set(S.get('lost_pictures', []))
for grp, keep in (('clips that LOST pictures', lambda n: n in lost), ('clips that kept every picture', lambda n: n not in lost)):
    cs = [n for n in clip if keep(n)]
    print(f"{grp} ({len(cs)}): " + "  ".join(f"{p} {sum(clip[n][p] for n in cs):g}" for p in ('PLAIN', 'W', 'U', 'V', 'C')))
