import json, collections
m = json.load(open('condmap_SECRET.json')); inv = {v: k for k, v in m.items()}; g = json.load(open('gmap6_SECRET.json'))
key = {f"{d['clip']}#{i}": q['type'] for d in map(lambda f: json.load(open(f)), __import__('glob').glob('key/*.json')) for i, q in enumerate(d['questions'])}
res = json.load(open('grade6_out.json')); S = collections.Counter(); T = collections.defaultdict(collections.Counter); C = collections.defaultdict(collections.Counter)
for r in res:
    o = g[r['id']]
    for j, v in r['marks'].items():
        cond = inv[o[int(j) - 1]]; S[cond] += v; T[key[r['id']]][cond] += v; C[r['id'].split('#')[0]][cond] += v
n = len(res); print('overall (of', n, '):', {c: f'{S[c]:.1f} ({100*S[c]/n:.0f}%)' for c in ['FULL','PLAIN','VPU','VPU3','EVEN','VPU4']})
for t in sorted(T): print(t, {c: T[t][c] for c in ['FULL','PLAIN','VPU','VPU3','EVEN','VPU4']})
for c in sorted(C): print(c, {x: C[c][x] for x in ['FULL','PLAIN','VPU','VPU3','EVEN','VPU4']})
