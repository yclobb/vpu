"""A's object detector inside B's tracker, scored on windows neither agent used (1113 @ 25 s, 1120 @ 16 s, 1125 @ 15 s)."""
import vl, track, evaluate, transcribe_shapes as A
def detect_A(img):
    sc = vl.parse(A.frame_to_vl(img)); out = []; bg = None
    for n in sc.order:
        s = sc.shapes[n]
        if n == "bg" or (s.w >= 470 and s.h >= 290):
            bg = bg or s.fill; continue
        out.append(dict(kind=s.kind, x=s.x, y=s.y, w=s.w, h=s.h, fill=s.fill or s.stroke or "#808080"))
    return out, bg
for key, start in (("1113", 25.0), ("1120", 16.0), ("1125", 15.0)):
    res = {}
    for name, kw in (("B tracker + v0 blobs", dict(palette=True)), ("B tracker + A objects", dict(detect=detect_A))):
        s, prog, frames, times, good = track.evaluate_clip(key, start, **kw); res[name] = s
    gf = [frames[i] for i in range(len(frames)) if good[i]]
    a = evaluate.score(gf, [A.frame_to_vl(f) for f in gf])
    print(f"{key}@{start:.0f}s: A per-frame {a['fg_iou']:.3f}/{a['fg_err']:.1f}/{a['words']*10:.0f} w/s | " +
          " | ".join(f"{k} {v['fg_iou']:.3f}/{v['fg_err']:.1f}/{v['words_s']:.0f} w/s" for k, v in res.items()), flush=True)
