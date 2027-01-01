"""whole-level deco flow from the live logs: per 10 s, section changes + flashes (vl.txt) vs sound level and hits (al.txt).
python levelflow.py HH:MM:SS HH:MM:SS  -> table; judge: does visual intensity follow the music, where are the transitions?"""
import sys, re, collections
L = '../footage/live/'; sec = lambda s: sum(float(x) * m for x, m in zip(s.split(':'), (3600, 60, 1)))
a, b = sec(sys.argv[1]), sec(sys.argv[2]); B = lambda t: int((t - a) // 10)
V = collections.defaultdict(lambda: [0, 0, []]); S = collections.defaultdict(list); W = {'silent': 0, 'soft': 1, 'mid': 2, 'loud': 3}; ev = collections.defaultdict(list)
for line in open(L + 'vl.txt', encoding='utf-8', errors='replace'):
    m = re.match(r'\s*(\d\d:\d\d:\d\d\.\d) (scene change|screen flash|flash)(?: at [\d.,]+ (\S+(?: \S+)?))?', line)
    if m and a <= sec(m[1]) < b:
        k = B(sec(m[1])); V[k][0 if m[2] == 'scene change' else 1] += 1
        if m[3]: V[k][2].append(m[3].split()[-1])
for line in open(L + 'al.txt', encoding='utf-8', errors='replace'):
    m = re.match(r'(\d\d:\d\d:\d\d) (.*)', line)
    if not m or not a <= sec(m[1]) < b: continue
    t = sec(m[1]); w = re.match(r'~ (\w+), ([\w-]+), (\w+), (\d+) hits', m[2])
    if w: S[B(t)].append((W.get(w[1], 0), int(w[4]), w[2]))
    elif not m[2].startswith('tempo'): ev[B(t)].append(m[2])
print('from  | scene ch | flashes | flash colours        | sound level 0-3 | hits/s | sound events')
for k in range(B(b - .01) + 1):
    s = S.get(k, []); lv = sum(x[0] for x in s) / len(s) if s else float('nan'); h = sum(x[1] for x in s) / len(s) if s else float('nan')
    print(f'+{k*10:3d}s | {V[k][0]:8d} | {V[k][1]:7d} | {",".join(sorted(set(V[k][2])))[:20]:20s} | {lv:15.1f} | {h:6.1f} | {"; ".join(ev[k])[:40]}')
