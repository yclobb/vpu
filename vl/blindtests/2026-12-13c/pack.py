"""N even pictures (320x180, labelled seconds) as 5-wide sheets + one narrow sheet for the remainder; prints tokens. python pack.py VIDEO DUR OUT TARGET_TOKENS"""
import sys, os, glob, shutil, math, numpy as np, cv2
sys.path.insert(0, os.getcwd()); import even_plus as E
def tok(d): return sum(math.ceil(cv2.imread(p).shape[1] / 28) * math.ceil(cv2.imread(p).shape[0] / 28) for p in glob.glob(d + '/sheet_*.png'))
def pack(video, dur, out, n):
    ts = (np.arange(n) + .5) * dur / n; shutil.rmtree(out, ignore_errors=True); os.makedirs(out); k = n // 5 * 5
    if k: E.frames(video, ts[:k], out)
    if n - k:
        E.frames(video, ts[k:], out + '_r', cols=n - k); shutil.move(out + '_r/sheet_0.png', out + f'/sheet_{len(glob.glob(out + "/sheet_*.png"))}.png'); shutil.rmtree(out + '_r')
    return tok(out)
def best(video, dur, out, target):
    n = min(range(1, 80), key=lambda n: abs(81.2 * n - target)); t = pack(video, dur, out, n)
    while t > target * 1.03 and n > 1: n -= 1; t = pack(video, dur, out, n)
    while t < target * .97: n += 1; t = pack(video, dur, out, n)
    return n, t
if __name__ == '__main__': print(best(sys.argv[1], float(sys.argv[2]), sys.argv[3], int(sys.argv[4])))
