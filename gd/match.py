"""which GD sprites are on a screen frame: outline (edge) template match, colour ignored (GD recolours everything).
python match.py FRAME.jpg [TOP]  -> best matches as (sheet/name, score, x, y, scale); writes FRAME_matches.png with boxes"""
import sys, os, glob, time, cv2, numpy as np
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'footage', 'gdtex'); SHEETS = ['GJ_GameSheet', 'GJ_GameSheet02', 'GJ_GameSheet03', 'GJ_GameSheet04']
def edges(g): return cv2.dilate(cv2.Canny(g, 60, 160), np.ones((3, 3), np.uint8)).astype(np.float32) / 255
def sprites(minpx=14):
    out = []
    for sh in SHEETS:
        for p in glob.glob(f'{T}/{sh}/*.png'):
            a = cv2.imread(p, cv2.IMREAD_UNCHANGED)
            if a is None or a.ndim < 3 or a.shape[2] < 4 or min(a.shape[:2]) < minpx: continue
            m = (a[..., 3] > 128).astype(np.uint8) * 255; e = cv2.Canny(m, 50, 150) | cv2.Canny(cv2.cvtColor(a[..., :3], cv2.COLOR_BGR2GRAY) & m, 60, 160)
            if e.mean() < 2: continue
            out.append((f'{sh}/{os.path.basename(p)}', e))
    return out
def run(frame, top=15, down=4, scales=(.6, .8, 1.0, 1.25, 1.6)):
    f = cv2.imread(frame); g = cv2.cvtColor(cv2.resize(f, None, fx=1 / down, fy=1 / down, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY); E = edges(g); hits = []
    for name, e in sprites():
        for s in scales:
            k = cv2.resize(e, None, fx=s / down * 1.5, fy=s / down * 1.5, interpolation=cv2.INTER_AREA).astype(np.float32) / 255   # hd sprite -> ~1080p screen: x1.5 (block 60 hd px ~ 90 screen px at 2240 wide)
            if min(k.shape) < 5 or k.shape[0] >= E.shape[0] or k.shape[1] >= E.shape[1] or k.sum() < 8: continue
            r = cv2.matchTemplate(E, k, cv2.TM_CCOEFF_NORMED); _, v, _, (x, y) = cv2.minMaxLoc(r); hits.append((v, name, x * down, y * down, s, k.shape[1] * down, k.shape[0] * down))
    hits.sort(reverse=True); keep = []
    for h in hits:
        if all(abs(h[2] - o[2]) > 40 or abs(h[3] - o[3]) > 40 for o in keep): keep.append(h)
        if len(keep) >= top: break
    for v, n, x, y, s, w, hh in keep: cv2.rectangle(f, (x, y), (x + w, y + hh), (0, 255, 255), 3); cv2.putText(f, n.split('/')[1][:22], (x, y - 4), 0, .7, (0, 255, 255), 2)
    cv2.imwrite(frame.replace('.jpg', '_matches.png'), f); return keep
if __name__ == '__main__':
    a = time.time(); K = run(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 15)
    for v, n, x, y, s, w, h in K: print(f'{v:.2f} {n} at {x},{y} scale {s}')
    print(f'{time.time() - a:.0f}s')
