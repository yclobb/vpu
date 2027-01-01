"""INDEPENDENT of hear.py: per-second loudness (dBFS) and 3 band levels (dB) of a file's audio, plain numbers, for answer keys."""
import sys, av, numpy as np
c = av.open(sys.argv[1]); a = c.streams.audio[0]; R = av.AudioResampler(format='flt', layout='mono', rate=16000); x = []
for fr in c.decode(a):
    for g in R.resample(fr): x.append(g.to_ndarray().ravel())
x = np.concatenate(x); sr = 16000; f = np.fft.rfftfreq(sr, 1 / sr)
print('sec  dBFS  low<250  mid250-4k  high>4k')
for s in range(len(x) // sr):
    y = x[s * sr:(s + 1) * sr]; P = np.abs(np.fft.rfft(y * np.hanning(sr))) ** 2 + 1e-12
    db = lambda m: 10 * np.log10(P[m].sum() / sr ** 2 + 1e-12)
    print(f'{s:4d} {20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9):6.1f} {db(f < 250):7.1f} {db((f >= 250) & (f < 4000)):7.1f} {db(f >= 4000):7.1f}')
