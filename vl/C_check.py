"""Coordinator-free check harness for subject_motion (instance C). Usage: python C_check.py KEY T0 T1 [seed]"""
import sys, cv2, numpy as np
sys.path.insert(0, "../attention"); import footage, subject_motion as S
key, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); seed = int(sys.argv[4]) if len(sys.argv) > 4 else 0
cap = cv2.VideoCapture(footage.CLIPS[key][0]); fps = cap.get(5); fr, ts = [], np.arange(t0, t1, 0.1)
for t in ts:
    cap.set(1, round(t * fps)); ok, f = cap.read()
    if not ok: break
    fr.append(cv2.resize(f, (480, 300), interpolation=cv2.INTER_AREA))
ts = ts[:len(fr)]
per, info = S.find_subject(fr, ts, return_blobs=True)
found = [i for i, b in enumerate(per) if b is not None]
print(f"{key} {t0}-{t1}s: coverage {len(found)}/{len(per)} = {len(found)/len(per):.0%}  vote {info}")
rng = np.random.default_rng(seed); pick = sorted(rng.choice(found, min(30, len(found)), replace=False)) if found else []
crops = []
for i in pick:
    x, y, w, h = per[i]; cx, cy = x + w // 2, y + h // 2
    big = cv2.copyMakeBorder(fr[i], 40, 40, 40, 40, cv2.BORDER_CONSTANT)
    c = big[cy:cy + 80, cx:cx + 80].copy()
    cv2.rectangle(c, (40 - w // 2, 40 - h // 2), (40 - w // 2 + w, 40 - h // 2 + h), (0, 0, 255), 1)
    c = cv2.resize(c, (96, 96), interpolation=cv2.INTER_NEAREST)
    cv2.putText(c, f"{len(crops)}:{ts[i]:.1f}", (1, 92), 0, 0.3, (0, 255, 255), 1); crops.append(c)
while len(crops) % 10: crops.append(np.zeros((96, 96, 3), np.uint8))
if crops: cv2.imwrite(f"C_{key}.png", np.vstack([np.hstack(crops[j:j + 10]) for j in range(0, len(crops), 10)]))
