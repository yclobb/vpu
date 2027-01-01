"""Test recorder for the 20-clip live test (runs NEXT TO live.py + live_hear.py, changes neither).
  python rec.py NAME SECONDS
Only while a YouTube window is in front (same gate as live.py). Saves to ../footage/test20/NAME/:
  frames/<epoch>.jpg  320x180, 2 a second   (plain pack + answer key; no video file)
  audio.tsv           per second: dB total, low <200 Hz, mid 200-2000, high >2000 (numbers only, no sound kept)
  vl.txt, al.txt      the live VPU's own lines from those seconds (copied at the end)"""
import sys, os, time, threading, math, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live, loopback

name, secs = sys.argv[1], float(sys.argv[2]); D = f'../footage/test20/{name}'; os.makedirs(f'{D}/frames', exist_ok=True)
grab = live.screen(); t0 = time.time(); on = [True]

def ears():
    out = open(f'{D}/audio.tsv', 'w'); out.write('t\tdb\tlow\tmid\thigh\n'); buf = np.zeros(0, np.float32); last = time.time()
    with loopback.Loop() as L:
        while on[0]:
            time.sleep(.1); buf = np.concatenate([buf, L.read()])
            if time.time() - last >= 1:
                x = buf; buf = np.zeros(0, np.float32); last += 1
                if len(x) < 256: out.write(f'{last - t0:.0f}\t-99\t-99\t-99\t-99\n'); continue
                S = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2; f = np.fft.rfftfreq(len(x), 1 / L.sr)
                db = lambda m: 10 * math.log10(S[m].sum() / len(x) ** 2 + 1e-12)
                out.write(f'{last - t0:.0f}\t{db(f >= 0):.1f}\t{db(f < 200):.1f}\t{db((f >= 200) & (f < 2000)):.1f}\t{db(f >= 2000):.1f}\n'); out.flush()

threading.Thread(target=ears, daemon=True).start(); n = 0
while time.time() < t0 + secs:
    a = time.time(); w, f = grab()
    if f is not None:
        cv2.imwrite(f'{D}/frames/{a:.2f}.jpg', cv2.resize(f, (320, 180), interpolation=cv2.INTER_AREA), [1, 90]); n += 1
    time.sleep(max(0, .5 - (time.time() - a)))
on[0] = False; time.sleep(.3)
lo, hi = time.strftime('%H:%M:%S', time.localtime(t0)), time.strftime('%H:%M:%S', time.localtime(t0 + secs))
for fn in ('vl.txt', 'al.txt'):
    L = [l for l in open(f'../footage/live/{fn}', encoding='utf-8') if lo <= l[:8] <= hi]
    open(f'{D}/{fn}', 'w', encoding='utf-8').writelines(L)
open(f'{D}/meta.txt', 'w').write(f'start {t0:.2f}\nseconds {secs}\nframes {n}\n')
print(name, n, 'frames', lo, '-', hi)
