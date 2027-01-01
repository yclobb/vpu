"""test23: 8 clips of 80 s from videos tests 20-22 never used, run through the PUBLIC code (vpu-public).
  python prep.py N   cut + process + pack clip N (1-8)
Folders: footage/test23/packs/{K,M}/cNN for readers (K = plain frames, M = VPU pack), packs/KEY/cNN for the question writer."""
import math, os, sys
from fractions import Fraction
import av, cv2, numpy as np
sys.path.insert(0, 'C:/Users/liu98/Documents/vpu-public/vpu')
import clip, hear, pack

F = 'C:/Users/liu98/Documents/vpu/footage/'
CLIPS = [('quiz2/cook.webm', 20), ('quiz2/cook.webm', 130), ('quiz2/re2.webm', 40), ('quiz2/re2.webm', 200),
         ('blind2/fez.webm', 60), ('blind2/fez.webm', 250), ('blind2/oo.webm', 60), ('blind2/oo.webm', 230)]
SECS = 80
n = int(sys.argv[1]); src, t0 = CLIPS[n - 1]; name = f'c{n:02d}'
T = F + 'test23/'; D = T + name; os.makedirs(D, exist_ok=True); mp4 = D + '/clip.mp4'


def cut():
    inp = av.open(F + src); v = inp.streams.video[0]
    with av.open(mp4, 'w') as out:
        vo = out.add_stream('mpeg4', rate=30); vo.width, vo.height, vo.pix_fmt, vo.bit_rate = v.width // 2 * 2, v.height // 2 * 2, 'yuv420p', 5_000_000
        ao = out.add_stream('aac', rate=44100); ao.layout = 'mono'
        done = 0; last = None
        for f in inp.decode(v):
            if f.time is None or f.time < t0 - 1: continue
            t = f.time - t0
            if t >= 0 and last is None: last = f
            while last is not None and done < SECS * 30 and done / 30 <= t:
                g = av.VideoFrame.from_ndarray(last.to_ndarray(format='rgb24'), format='rgb24'); g.pts = done; g.time_base = Fraction(1, 30)
                out.mux(vo.encode(g)); done += 1
            last = f if t >= 0 else None
            if done >= SECS * 30: break
        out.mux(vo.encode())
        inp.close(); inp = av.open(F + src); r = av.AudioResampler('fltp', 'mono', 44100); X = []; start = None
        for f in inp.decode(audio=0):
            if f.time is None or f.time < t0 - .5: continue
            if f.time > t0 + SECS + 1: break
            if start is None: start = f.time
            X += [p.to_ndarray()[0] for p in r.resample(f)]
        x = np.concatenate(X)[max(0, int((t0 - start) * 44100)):][:SECS * 44100].astype(np.float32)
        for i in range(0, len(x), 1024):
            a = av.AudioFrame.from_ndarray(x[None, i:i + 1024].copy(), format='fltp', layout='mono'); a.sample_rate = 44100; a.pts = i; out.mux(ao.encode(a))
        out.mux(ao.encode())


def sheets(frames, out, w, h, cols, per):
    os.makedirs(out, exist_ok=True)
    for i in range(0, len(frames), per):
        g = frames[i:i + per]; S = np.zeros((math.ceil(len(g) / cols) * h, min(cols, len(g)) * w, 3), np.uint8)
        for j, (t, p) in enumerate(g):
            im = cv2.resize(cv2.imread(p), (w, h), interpolation=cv2.INTER_AREA)
            cv2.putText(im, f'{t:.1f}s', (4, 18), 0, .5, (0, 0, 0), 3); cv2.putText(im, f'{t:.1f}s', (4, 18), 0, .5, (255, 255, 255), 1)
            S[j // cols * h:(j // cols + 1) * h, j % cols * w:(j % cols + 1) * w] = im
        cv2.imwrite(f'{out}/sheet{i // per + 1}.png', S)


cut(); clip.process(mp4, D)
fr = sorted((float(p[:-4]), f'{D}/frames/{p}') for p in os.listdir(D + '/frames'))
sheets(pack.pick_even(fr, int(3000 // (pack.image_tokens(1280, 720) / 16))), f'{T}packs/K/{name}', 320, 180, 4, 16)      # same PLAIN rule as tests 20-22
pics, tok = pack.pack(D, f'{T}packs/M/{name}')
sheets(fr, f'{T}packs/KEY/{name}', 240, 135, 5, 20)
x = hear.load(mp4)
with open(f'{T}packs/KEY/{name}/audio.tsv', 'w') as o:
    o.write('t\tdb\tlow\tmid\thigh\n')
    for i in range(0, len(x) - hear.SR + 1, hear.SR):
        a = x[i:i + hear.SR]; S = np.abs(np.fft.rfft(a * np.hanning(len(a)))) ** 2; q = np.fft.rfftfreq(len(a), 1 / hear.SR)
        db = lambda m: 10 * math.log10(S[m].sum() / len(a) ** 2 + 1e-12)
        o.write(f'{i // hear.SR}\t{db(q >= 0):.1f}\t{db(q < 200):.1f}\t{db((q >= 200) & (q < 2000)):.1f}\t{db(q >= 2000):.1f}\n')
print(name, src, t0, 'frames', len(fr), '| VPU pack', pics, 'pictures', tok, 'tok | sound', len(x) / hear.SR)
