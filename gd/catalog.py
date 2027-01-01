"""labelled contact sheets of GD sprites (base layers only: colour/glow/detail layers are parts of the same object).
-> footage/gdcat/cat_NN.png (numbered tiles) + footage/gdcat/cat.tsv (number, sheet/name). Local only."""
import os, glob, re, cv2, numpy as np
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'footage'); O = f'{T}/gdcat'; os.makedirs(O, exist_ok=True)
SKIP = re.compile(r'color|glow|Glow|_shine|_detail|_2_001|_b_001|_c_001|particle|anim\d|_bg_', re.I); S, C, R = 72, 20, 12
P = []
for sh in ['GJ_GameSheet', 'GJ_GameSheet02', 'GJ_GameSheet03', 'GJ_GameSheet04']:
    for p in sorted(glob.glob(f'{T}/gdtex/{sh}/*.png')):
        n = os.path.basename(p)
        if SKIP.search(n): continue
        a = cv2.imread(p, cv2.IMREAD_UNCHANGED)
        if a is None or a.ndim < 3 or a.shape[2] < 4 or (a[..., 3] > 0).mean() < .02 or max(a.shape[:2]) < 10: continue
        P.append((f'{sh}/{n}', a))
tsv = open(f'{O}/cat.tsv', 'w'); per = C * R
for s in range(0, len(P), per):
    img = np.full((R * (S + 14), C * S, 3), 60, np.uint8)
    for k, (name, a) in enumerate(P[s:s + per]):
        i = s + k; r, c = divmod(k, C); f = S / max(a.shape[:2]); a = cv2.resize(a, (max(1, int(a.shape[1] * f)), max(1, int(a.shape[0] * f))), interpolation=cv2.INTER_AREA)
        al = a[..., 3:4] / 255; rgb = a[..., :3].astype(float); rgb = np.where(rgb.max(2, keepdims=True) < 40, 255 - rgb, rgb)   # black-only sprites shown white so the shape is visible
        y, x = r * (S + 14) + (S - a.shape[0]) // 2, c * S + (S - a.shape[1]) // 2; reg = img[y:y + a.shape[0], x:x + a.shape[1]]
        img[y:y + a.shape[0], x:x + a.shape[1]] = (reg * (1 - al) + rgb * al).astype(np.uint8); cv2.putText(img, str(i), (c * S + 2, r * (S + 14) + S + 11), 0, .38, (0, 255, 255), 1); tsv.write(f'{i}\t{name}\n')
    cv2.imwrite(f'{O}/cat_{s // per:02d}.png', img)
print(len(P), 'base sprites,', -(-len(P) // per), 'sheets')
