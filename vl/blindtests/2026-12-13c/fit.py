import sys, glob, math, os, shutil, subprocess, cv2
tok = lambda d: sum(math.ceil(cv2.imread(p).shape[1] / 28) * math.ceil(cv2.imread(p).shape[0] / 28) for p in glob.glob(d + '/sheet_*.png'))
def fit(video, dur, out, target):
    lo, hi = 3.0, 120.0
    for _ in range(9):
        e = (lo * hi) ** .5; shutil.rmtree(out, ignore_errors=True)
        subprocess.run([sys.executable, 'even_plus.py', video, '0', str(dur), out, '--every', f'{e:.2f}', '--no-text'], capture_output=True)
        t = tok(out)
        if abs(t - target) <= .03 * target: return e, t
        lo, hi = (lo, e) if t < target else (e, hi)
    return e, t
if __name__ == '__main__': print(fit(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])))
