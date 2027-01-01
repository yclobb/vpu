"""Precompute CAMERA and SPEECH note lines for each test clip (cached, so pack6 builds stay fast).
  python extra.py cam 22-01 ...      camcache/<clip>.txt     (camera.py: zoom with box, pan, tilt, roll)
  python extra.py speech 22-01 ...   speechcache/<clip>.txt  (faster-whisper base, CPU int8)
  'all' = every test22/test23 clip."""
import os, sys
import numpy as np
from looks import clips, HERE, FOOT

def audio_path(name):
    t, k = name.split('-')
    return f'{FOOT}/test22/rec/test22-{k}.webm' if t == '22' else clips()[name]   # test22 mp4s have no audio track

def cam(name):
    import camera
    T, F = camera.read(clips()[name]); S = camera.steps(F)
    return [camera.describe(e) for e in camera.moves(T, S, F=F)]

_model = None
def speech(name):
    global _model
    import av
    from faster_whisper import WhisperModel
    if _model is None: _model = WhisperModel('base', device='cpu', compute_type='int8')
    c = av.open(audio_path(name)); r = av.AudioResampler(format='flt', layout='mono', rate=16000); a = []
    for fr in c.decode(audio=0):
        for g in r.resample(fr): a.append(g.to_ndarray().ravel())
    segs, info = _model.transcribe(np.concatenate(a).astype(np.float32), vad_filter=True)
    return [f'{s.start:.1f}-{s.end:.1f}s "{s.text.strip()}"' for s in segs]

if __name__ == '__main__':
    kind, names = sys.argv[1], sys.argv[2:]
    if names == ['all']: names = list(clips())
    d = f'{HERE}/{kind}cache'; os.makedirs(d, exist_ok=True)
    for n in names:
        lines = cam(n) if kind == 'cam' else speech(n)
        open(f'{d}/{n}.txt', 'w', encoding='utf-8').write('\n'.join(lines))
        print(n, len(lines), 'lines', flush=True)
