"""VL v3 for a clip: A's detector, pruned by the trained shape-value model, inside B's tracker, plus the
self-trained subject (`subject` + unsupervised states). Usage: python build_v3.py KEY T0 T1 OUT"""
import sys, numpy as np
sys.path.insert(0, "../attention")
import footage, vl, track, prune_model as M, transcribe_shapes as A, subject_selftrain as S, player as P, add_subject as AS
key, t0, t1, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
PRUNE = len(sys.argv) > 5 and sys.argv[5] == "prune"   # accuracy first (Lucas): pruning off by default
model = None
if PRUNE:   # the prune model is trained on GD clips; only build it when pruning is on (was trained every build)
    tr = sum([M.grab(k, footage.CLIPS[k][1] + 1.5 + 1.7 * np.arange(8)) for k in ("1113", "1120", "1206")], [])
    Xs, Ys, _ = M.build(tr); model = M.ridge(np.vstack(Xs), np.concatenate(Ys), lam=10.0)
def detect(img):
    code = A.frame_to_vl(img); sc = vl.parse(code); fgm = M.E.fg_mask(img) if PRUNE else None
    if PRUNE:
        x, names = M.features(img, sc, code, fgm)
        keep = set(n for n, v in zip(names, model(x)) if v > 0) if len(names) else set()
    else: keep = None   # keep every shape
    out, bg = [], None
    for n in sc.order:
        s = sc.shapes[n]
        if n == "bg" or (s.w >= 470 and s.h >= 290): bg = bg or s.fill; continue
        if keep is None or n in keep: out.append(dict(kind=s.kind, x=s.x, y=s.y, w=s.w, h=s.h, fill=s.fill or s.stroke or "#808080"))
    return out, bg
prog, frames, times, good = track.clip_to_vl(footage.CLIPS[key][0], t0, t1, 10.0, detect=detect, return_frames=True)
import subject_motion as SM, pace
# subject = what the camera follows, from motion (12/21 + 7/19 player hits vs 0/21 for the colour/self-trained finders)
import subject_track as STK   # B2: union of detectors + per-axis region prior + per-detector strength + Viterbi path
P.find_subject = lambda fr, link=60: STK.find_subject(lambda: iter(fr))[0]
import renderback as RB
# render-back rule (B3 12-11): drop shapes whose drawing makes the picture WORSE in their own box. Held-out frames:
# SuperTux 33.8->27.6, GD dev1113 28.1->18.8 mean render error; 30-50% fewer shapes.
prog, _nd, _ns = RB.prune(prog, frames, times)
prog2 = AS.add_subject(prog, frames, times)
prog2 = pace.add_pace(prog2, frames, times)
import os, add_residual as AR
prog2 = AR.add_residual(prog2, frames, times, os.path.dirname(out), os.path.splitext(os.path.basename(out))[0])
vl.parse(prog2)
open(out, "w").write(prog2); print(len(prog2), "chars", f"{len(prog2)/3/(t1-t0):.0f}-{len(prog2)/4/(t1-t0):.0f} tok/s est")
