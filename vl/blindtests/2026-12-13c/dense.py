"""key-writer's frames: one every 1 s, 160x90, 10 across, 10 rows a sheet, labelled seconds. python dense.py VIDEO DUR OUT"""
import sys, os, numpy as np, cv2
sys.path.insert(0, os.getcwd()); import even_plus as E
v, dur, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]; os.makedirs(out, exist_ok=True); ts = np.arange(0, dur, 1.0)
G = [f for p in [E.grab(v, list(c), 160, 90) for c in np.array_split(ts, 8)] for f in p]
for f, t in zip(G, ts): cv2.putText(f, f'{t:.0f}', (3, 12), 0, .4, (0, 0, 0), 3); cv2.putText(f, f'{t:.0f}', (3, 12), 0, .4, (0, 255, 255), 1)
while len(G) % 10: G.append(np.zeros_like(G[0]))
for s in range(0, len(G), 100): cv2.imwrite(f'{out}/d_{s // 100}.png', np.vstack([np.hstack(G[r:r + 10]) for r in range(s, min(s + 100, len(G)), 10)]))
print(out, len(ts))
