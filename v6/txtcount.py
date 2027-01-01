import numpy as np, cv2, sys
from looks import clips
from txtchange import changes, GW, GH
for k in sorted(clips()):
    T, hit, _ = changes(clips()[k]); n, lab = 0, None
    active = hit.any((1, 2)); busy = hit.mean(0) > .2                    # cells changing in >20% of frames = always-busy area
    ev = []
    for i in range(len(T)):
        h = hit[i] & ~busy
        if h.sum() == 0: continue
        if ev and T[i] - ev[-1][1] <= .41 and (h & ev[-1][2]).any(): ev[-1][1] = T[i]; ev[-1][2] |= h
        else: ev.append([T[i], T[i], h.copy()])
    print(f'{k}: frames with a hit {active.mean()*100:3.0f}%  busy cells {int(busy.sum()):3d}  events {len(ev):3d}  (~{len(ev)*20} tok as crops, ~{len(ev)*7} as text)', flush=True)
