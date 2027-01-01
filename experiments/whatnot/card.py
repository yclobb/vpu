"""Wait until the card stand shows something new, then save card.jpg (card + lot info crop) and print its time.
  python card.py [timeout_s]"""
import sys, glob, os, time, cv2, numpy as np
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'footage', 'live', 'big'); O = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'card.jpg')
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'last.npy'); END = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 90)
def newest():
    f = sorted(glob.glob(B + '/*.jpg'))
    return f[-2] if len(f) > 1 else None          # second newest: fully written
last = np.load(S) if os.path.exists(S) else None; prev = None; seenp = None
while time.time() < END:
    p = newest(); im = cv2.imread(p) if p else None
    if im is None or p == seenp: time.sleep(.08); continue
    seenp = p
    h, w = im.shape[:2]; sx, sy = w / 2240, h / 1339
    card = im[int(560*sy):int(1060*sy), int(870*sx):int(1350*sx)]; info = im[int(1050*sy):int(1190*sy), int(610*sx):int(1610*sx)]
    g = cv2.resize(cv2.cvtColor(card, cv2.COLOR_BGR2GRAY), (48, 60)).astype(np.float32)
    still = prev is not None and np.abs(g - prev).mean() < 5   # card settled (not mid-move / blurry)
    sharp = cv2.Laplacian(cv2.cvtColor(card, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var() > 60
    prev = g
    if still and sharp and (last is None or np.abs(g - last).mean() > 14):
        info = cv2.resize(info, (card.shape[1], int(info.shape[0] * card.shape[1] / info.shape[1])))
        o = np.vstack([card, info]); o = cv2.resize(o, (300, int(o.shape[0] * 300 / o.shape[1])), interpolation=cv2.INTER_AREA); cv2.imwrite(O, o, [1, 85]); np.save(S, g)
        print(os.path.basename(p)[:-4].replace('-', ':'), 'std', round(float(g.std()), 1)); sys.exit(0)
    time.sleep(.3)
print('timeout')
