"""Odd videos that could break even_plus. python edge_cases.py  -> makes them once, runs the real command on each."""
import cv2, numpy as np, os, subprocess, sys
D = 'blindtests/edge/'; rng = np.random.default_rng(0); bg = cv2.GaussianBlur(rng.integers(0, 255, (360, 640, 3), np.uint8), (0, 0), 9); bg = cv2.normalize(bg, None, 0, 255, cv2.NORM_MINMAX)
def mk(name, sec, f, fps=30, size=(640, 360)):
    p = D + name + '.mp4'
    if os.path.exists(p): return
    v = cv2.VideoWriter(p, cv2.VideoWriter_fourcc(*'mp4v'), fps, size)
    for i in range(round(sec * fps)): v.write(f(i / fps))
    v.release()
def word(t, words, every, s=.6):
    im = bg.copy(); cv2.rectangle(im, (250, 160), (420, 190), (0, 0, 0), -1); cv2.putText(im, words[int(t / every) % len(words)], (256, 182), 0, s, (255, 255, 255), 1); return im
mk('half_second', .5, lambda t: bg); mk('two_seconds', 2, lambda t: np.roll(bg, int(t * 60), 1)); mk('black', 12, lambda t: bg * 0)
mk('frozen', 12, lambda t: bg); mk('talking', 24, lambda t: word(t, ['hello', 'who are you', 'go left', 'run away'], 3))
mk('tiny_counter', 24, lambda t: word(t, ['x1', 'x2', 'x3', 'x4'], 3, .4)); mk('slow_fade', 30, lambda t: (bg * (1 - t / 30)).astype(np.uint8))
mk('portrait', 12, lambda t: np.roll(cv2.resize(bg, (360, 640)), int(t * 60), 0), size=(360, 640)); mk('fps60', 12, lambda t: np.roll(bg, int(t * 60), 1), 60); mk('fps5', 12, lambda t: np.roll(bg, int(t * 60), 1), 5)
mk('cut_each_s', 12, lambda t: np.roll(bg[:, :, ::-1] if int(t) % 2 else 255 - bg, int(t) * 90, 1)); mk('small_mover', 24, lambda t: cv2.circle(bg.copy(), (int(30 + t * 24), 300), 5, (0, 0, 255), -1) )
if __name__ == '__main__':
    for n in sorted(os.listdir(D)):
        if not n.endswith('.mp4'): continue
        c = cv2.VideoCapture(D + n); T = c.get(7) / c.get(5)
        for t1, tag in ((T, ''), (T + 5, ' (asked past the end)')):
            r = subprocess.run([sys.executable, 'even_plus.py', D + n, '0', str(t1), D + 'out_' + n[:-4]], capture_output=True, text=True)
            print(f'{n[:-4]:13s}{tag:24s}', 'CRASH ' + r.stderr.strip().splitlines()[-1][:110] if r.returncode else ' | '.join(l for l in r.stdout.splitlines() if 'Measured' not in l))
