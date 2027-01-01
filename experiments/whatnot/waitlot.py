"""Block until the lot bar (title/price) changes or the show changes, then run snap.py.  python waitlot.py [timeout]"""
import glob, os, sys, time, subprocess, cv2, numpy as np
D = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(D, '..', '..', 'footage', 'live', 'big'); END = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 120)
def bar():
    f = sorted(glob.glob(B + '/*.jpg'))[-2:-1]
    im = cv2.imread(f[0]) if f else None
    if im is None: return None
    h, w = im.shape[:2]; sx, sy = w / 2240, h / 1339
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); col = hsv[:, int(1000*sx):int(1500*sx)]
    ys = np.where((((col[..., 0] > 20) & (col[..., 0] < 35) & (col[..., 1] > 150) & (col[..., 2] > 180)).mean(1) > .8))[0]
    dy = (ys[0] / sy - 1205) if len(ys) else 0
    b = im[int((1050 + dy) * sy):int((1150 + dy) * sy), int(750 * sx):int(1100 * sx)]
    if not b.size: return None
    hb = cv2.cvtColor(b, cv2.COLOR_BGR2HSV); txt = ((hb[..., 2] > 225) & (hb[..., 1] < 40)).astype(np.float32) * 255   # white overlay text only
    return cv2.resize(txt, (112, 20), interpolation=cv2.INTER_AREA)
a = bar()
while time.time() < END:
    time.sleep(1.5); b = bar()
    if a is None or b is None or a.shape != b.shape: a = b; continue
    if np.abs(a - b).mean() > 10: break
subprocess.run([sys.executable, os.path.join(D, 'snap.py')])
