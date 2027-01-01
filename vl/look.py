"""Claude's `look` (docs/VPU-design.md): open the spot a VL line points to, from the original video, not the small pictures.
  python look.py VIDEO OUT.png  T X Y  [T X Y ...]      X Y = the place in the VL line (0-1, or pixels); whole frame: T alone as "T - -"
Each look is 420x240 px of the original (~135 tokens on a strip)."""
import sys, math, cv2, numpy as np
def look(path, spots, w=420, h=240):
    c = cv2.VideoCapture(path); vf = c.get(5); out = []
    for t, x, y in spots:
        c.set(1, min(max(0, round(t * vf)), int(c.get(7)) - 1)); ok, f = c.read()
        if not ok: f = np.zeros((h, w, 3), np.uint8)
        H, W = f.shape[:2]
        if x is None: r = min(w / W, h / H); g = cv2.resize(f, None, fx=r, fy=r, interpolation=cv2.INTER_AREA)
        else:
            x, y = (x * W if x <= 1 else x), (y * H if y <= 1 else y); a, b = int(np.clip(x - w / 2, 0, max(0, W - w))), int(np.clip(y - h / 2, 0, max(0, H - h))); g = f[b:b + h, a:a + w]
        im = np.zeros((h, w, 3), np.uint8); im[:min(h, g.shape[0]), :min(w, g.shape[1])] = g[:h, :w]
        cv2.putText(im, f'{t:.1f}s', (5, h - 8), 0, .5, (0, 0, 0), 4); cv2.putText(im, f'{t:.1f}s', (5, h - 8), 0, .5, (0, 255, 255), 1); out.append(im)
    while len(out) % min(4, len(out)): out.append(np.zeros((h, w, 3), np.uint8))
    n = min(4, len(out)); return np.vstack([np.hstack(out[i:i + n]) for i in range(0, len(out), n)])
if __name__ == '__main__':
    v = sys.argv[3:]; num = lambda q: None if q == '-' else float(q)
    im = look(sys.argv[1], [(float(v[i]), num(v[i + 1]), num(v[i + 2])) for i in range(0, len(v), 3)]); cv2.imwrite(sys.argv[2], im); print(math.ceil(im.shape[1] / 28) * math.ceil(im.shape[0] / 28), 'tok')
