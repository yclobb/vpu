"""sheet of the best looks in a clip: whole picture with the cell marked | what the reader has now | the close-up"""
import sys, cv2, numpy as np
from looks import *
name, n = sys.argv[1], int(sys.argv[2])
d = np.load(f'{HERE}/tables/{name}.npz'); T, r = d['T'], d['reward'].copy()
cap = cv2.VideoCapture(clips()[name]); rows = []
for _ in range(n):
    t, a = np.unravel_index(r.argmax(), r.shape); v = r[t, a]
    r[max(0, t - 4):t + 5, a] = 0                       # not the same spot again within 2 s
    cap.set(1, round(T[t] * cap.get(5))); f = cv2.resize(cap.read()[1], (W, H), interpolation=3)
    x, y = a % GX * CW, a // GX * CH
    tile = cv2.resize(cv2.resize(f, TILE, interpolation=3), (W, H), interpolation=2)
    whole = cv2.rectangle(f.copy(), (x, y), (x + CW, y + CH), (0, 0, 255), 5)
    row = np.hstack([cv2.resize(whole, (268, 150)), cv2.resize(tile[y:y+CH, x:x+CW], (168, 150)), cv2.resize(f[y:y+CH, x:x+CW], (168, 150))])
    cv2.putText(row, f'{T[t]:.1f}s {v:.2f}', (5, 20), 0, .6, (0, 255, 255), 2); rows.append(row)
while len(rows) % 3: rows.append(np.zeros_like(rows[0]))
cv2.imwrite(sys.argv[3], np.vstack([np.hstack(rows[i:i+3]) for i in range(0, len(rows), 3)]))
