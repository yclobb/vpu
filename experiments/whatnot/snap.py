"""Newest live frame -> snap.jpg = stream (card + lot bar) | chat column, small. Prints frame time.  python snap.py"""
import glob, os, cv2, numpy as np
D = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(D, '..', '..', 'footage', 'live', 'big')
f = sorted(glob.glob(B + '/*.jpg')); im = None
for p in reversed(f[-3:-1] or f[-1:]):
    im = cv2.imread(p)
    if im is not None: break
h, w = im.shape[:2]; sx, sy = w / 2240, h / 1339
c = lambda x0, y0, x1, y1: im[int(y0*sy):int(y1*sy), int(x0*sx):int(x1*sx)]
hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); col = hsv[:, int(1000*sx):int(1500*sx)]
yel = ((col[..., 0] > 20) & (col[..., 0] < 35) & (col[..., 1] > 150) & (col[..., 2] > 180)).mean(1) > .8   # yellow Bid button rows
ys = np.where(yel)[0]; dy = (ys[0] / sy - 1205) if len(ys) else 0                                   # page scroll offset vs default layout
stream = c(612, 420 + dy, 1640, 1190 + dy); chat = c(1680, max(130, 330 + dy), 2195, 1210 + dy)
H = 560
stream = cv2.resize(stream, (int(stream.shape[1] * H / stream.shape[0] * .62), int(H * .62)), interpolation=cv2.INTER_AREA)
chat = cv2.resize(chat, (int(chat.shape[1] * H / chat.shape[0]), H), interpolation=cv2.INTER_AREA)
pad = np.zeros((H - stream.shape[0], stream.shape[1], 3), np.uint8)
cv2.imwrite(os.path.join(D, 'snap.jpg'), np.hstack([np.vstack([stream, pad]), chat]), [1, 85])
print(os.path.basename(p)[:-4].replace('-', ':'))
