"""Scores from grade_out.json, by pack and question type; old answers' original marks shown for grader drift."""
import json
from collections import defaultdict
BT = 'C:/Users/liu98/Documents/vpu-public/blind_tests'
S = json.load(open('SECRET.json')); G = json.load(open('gmap_SECRET.json')); out = {o['id']: o['marks'] for o in json.load(open('grade_out.json', encoding='utf-8'))}
tot = defaultdict(lambda: defaultdict(float)); n = defaultdict(int); old = defaultdict(float); per_clip = defaultdict(lambda: defaultdict(float))
for c, name in S['clips'].items():
    t, k = name.split('-'); qs = json.load(open(f'{BT}/test{t}/c{k}.json', encoding='utf-8'))
    for i, q in enumerate(qs):
        iid = f'{c}-q{i+1}'; marks = {G[iid][lab]: float(m) for lab, m in out[iid].items()}
        for kind in ('ALL', 'SOUND' if q['type'] == 'SOUND' else 'NOT SOUND', q['type']):
            n[kind] += 1
            for p, m in marks.items(): tot[p][kind] += m
        for p in ('PLAIN', 'VPU5'): old[p] += q['answers'][p]['mark']
        for p, m in marks.items(): per_clip[name][p] += m
kinds = ['ALL', 'SOUND', 'NOT SOUND'] + sorted(k for k in n if k not in ('ALL', 'SOUND', 'NOT SOUND'))
names = {'PLAIN': 'plain 3000', 'VPU5': 'VPU5 3000', 'X': 'VPU6 3000', 'Y': 'VPU6 1500'}
print(f"{'':12}" + ''.join(f'{k}/{n[k]:<4}'.rjust(13) for k in kinds))
for p in ('PLAIN', 'VPU5', 'X', 'Y'): print(f'{names[p]:12}' + ''.join(f'{tot[p][k]:13g}' for k in kinds))
print('grader drift (old answers, original marks -> now):', {p: (old[p], tot[p]['ALL']) for p in old})
import numpy as np
for a, b in (('X', 'PLAIN'), ('X', 'VPU5'), ('Y', 'PLAIN')):
    d = np.array([per_clip[c][a] - per_clip[c][b] for c in per_clip]); print(f'{names[a]} minus {names[b]}: {d.sum():+g} ({d.mean():+.2f} +- {d.std(ddof=1)/len(d)**.5:.2f} per clip, better on {(d>0).sum()}, worse on {(d<0).sum()} of 23)')
