"""Recompute the pace line over a whole video (one video-wide median) and write it into chunk VLs.
Usage: python repace.py CLIPKEY T0 T1 CHUNK.vl:start ...   (streams frames at 10 fps; low memory)"""
import sys, re, cv2, numpy as np, pace
sys.path.insert(0, "../attention"); import footage
key, T0, T1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
c = cv2.VideoCapture(footage.CLIPS[key][0]); c.set(cv2.CAP_PROP_POS_MSEC, T0 * 1000)
fps = c.get(cv2.CAP_PROP_FPS) or 30; step = max(1, round(fps / 10)); fr, ts, i = [], [], 0
while True:
    ok, f = c.read(); t = T0 + i / fps
    if not ok or t >= T1: break
    if i % step == 0: fr.append(cv2.resize(f, (480, 300))); ts.append(t - T0)
    i += 1
whole = pace.add_pace("", fr, ts)
lines = [l for l in whole.splitlines() if l.startswith("# pace")]
print("\n".join(lines))
for spec in sys.argv[4:]:
    path, st = spec.rsplit(":", 1); st = float(st); body = open(path, encoding="utf-8").read().splitlines()
    end = st + max(1.0, max([float(m) for l in body for m in re.findall(r"^# shapes \d+-(\d+)s", l)] or [20]))
    keep = [lines[0] + f" (whole video; times below are relative to this chunk, which starts at {st:.1f}s of the video)"]
    for l in lines[1:]:
        m = re.match(r"# pace (\d+)-(\d+)s: (.*)", l)
        if m and float(m[2]) > st and float(m[1]) < end:
            keep.append(f"# pace {max(float(m[1]) - st, 0):.0f}-{min(float(m[2]), end) - st:.0f}s: {m[3]}")
    body = [l for l in body if not l.startswith("# pace")] + keep
    open(path, "w", encoding="utf-8").write("\n".join(body) + "\n")
