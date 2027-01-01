"""TEST20: run one recorded clip through the FROZEN live VPU, output to its own folder (never touches footage/live).
  python vpu_clip.py CLIP.webm OUTDIR SECONDS
OUTDIR/vl.txt = live.py's lines (real-time replay, same loop/gates); OUTDIR/al.txt = live_hear's Ear on the clip's sound;
OUTDIR/frames/<t>.jpg = 320x180, 2 a second (plain pack + key); OUTDIR/audio.tsv = per-second dB total/low/mid/high (key)."""
import sys, os, math, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live, hear as H
src, out, secs = sys.argv[1], sys.argv[2], float(sys.argv[3]); os.makedirs(f'{out}/frames', exist_ok=True)
mp4 = src.rsplit('.', 1)[0] + '.mp4'                                     # MediaRecorder webm: no seek index / bogus fps -> constant 30 fps mp4, frames by timestamp
if not os.path.exists(mp4):
    c = cv2.VideoCapture(src); w = None; k = 0; f0 = None
    while True:
        ok, f = c.read()
        if not ok: break
        if f.shape[1] > 854: f = cv2.resize(f, (854, round(854 * f.shape[0] / f.shape[1])), interpolation=cv2.INTER_AREA)
        if w is None: w = cv2.VideoWriter(mp4, cv2.VideoWriter_fourcc(*'mp4v'), 30, (f.shape[1], f.shape[0]))
        t = c.get(cv2.CAP_PROP_POS_MSEC) / 1000
        while k / 30 <= t: w.write(f); k += 1
    w.release()
vid = mp4
c = cv2.VideoCapture(vid); k = 0; nxt = 0.0
while True:
    ok, f = c.read()
    if not ok: break
    t = c.get(cv2.CAP_PROP_POS_MSEC) / 1000
    if t > secs: break
    if t >= nxt: cv2.imwrite(f'{out}/frames/{t:07.2f}.jpg', cv2.resize(f, (320, 180), interpolation=cv2.INTER_AREA), [1, 90]); nxt += .5
x = H.load(src)[: int(secs * H.SR)]
with open(f'{out}/audio.tsv', 'w') as o:
    o.write('t\tdb\tlow\tmid\thigh\n')
    for i in range(0, len(x) - H.SR + 1, H.SR):
        a = x[i:i + H.SR]; S = np.abs(np.fft.rfft(a * np.hanning(len(a)))) ** 2; fq = np.fft.rfftfreq(len(a), 1 / H.SR)
        db = lambda m: 10 * math.log10(S[m].sum() / len(a) ** 2 + 1e-12)
        o.write(f'{i // H.SR}\t{db(fq >= 0):.1f}\t{db(fq < 200):.1f}\t{db((fq >= 200) & (fq < 2000)):.1f}\t{db(fq >= 2000):.1f}\n')
al = subprocess.run([sys.executable, 'live_hear.py', src], capture_output=True, text=True, encoding='utf-8').stdout
open(f'{out}/al.txt', 'w', encoding='utf-8').write(''.join(l + '\n' for l in al.splitlines() if l.strip() and float(l.split()[0]) <= secs))
import time; z = time.time(); live.OUT = out; live.run(live.video(vid, 0), secs, lambda t: f'{t - z:.2f}')
