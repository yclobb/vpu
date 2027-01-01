"""after both answers_P*.txt exist: X/Y-shuffle per question -> to_grade.txt (+ xy_map.json); after grades.txt ("A1 X=1 Y=0.5 | why"): python shuffle.py score"""
import re, json, random, sys
B = '../footage/blind3/'; K = 'blindtests/2026-12-13c/'
if len(sys.argv) > 1 and sys.argv[1] == 'score':
    M = json.load(open(K + 'xy_map.json')); P = json.load(open(B + 'map.json')); T = dict(re.findall(r'^(A\d+|B\d+) \[([\w/]+)\]', open(K + 'key.txt', encoding='utf-8').read(), re.M)); S = {}
    for line in open(K + 'grades.txt', encoding='utf-8'):
        m = re.match(r'\s*([AB]\d+)\s+X=([\d.]+)\s+Y=([\d.]+)', line)
        if not m: continue
        q, x, y = m.groups(); v = 'st8' if q[0] == 'A' else 'oo'
        for lab, sc in (('X', float(x)), ('Y', float(y))):
            k = P[M[q][0 if lab == 'X' else 1]][v]; S[(v, k, 'all')] = S.get((v, k, 'all'), 0) + sc; S[(k, T[q])] = S.get((k, T[q]), 0) + sc
    for k in sorted(S, key=str): print(k, S[k])
else:
    A = {r: dict(re.findall(r'^([AB]\d+):\s*(.*)$', open(B + f'answers_{r}.txt', encoding='utf-8').read(), re.M)) for r in ('P1', 'P2')}
    rng = random.Random(7); M = {}; out = []
    for q in sorted(A['P1'], key=lambda s: (s[0], int(s[1:]))):
        o = ['P1', 'P2']; rng.shuffle(o); M[q] = o; out.append(f"{q}\n  X: {A[o[0]].get(q, '(none)')}\n  Y: {A[o[1]].get(q, '(none)')}")
    open(K + 'to_grade.txt', 'w', encoding='utf-8').write('\n'.join(out)); json.dump(M, open(K + 'xy_map.json', 'w')); print(len(out), 'to grade')
