"""Hybrid reader input: VL decides WHERE TO LOOK. Keyframes are placed where the VL says something happens (new things
seen, the view changing direction/speed, the subject lost), not evenly; plus a slim text timeline of what frames can't
show well (motion in words, pace). Same frame budget as uniform sampling, aimed attention.
Usage: python hybrid.py CLIPKEY T0 VL_LABELLED OUTDIR N_FRAMES"""
import sys, re, os, cv2, numpy as np, vl, compress2
sys.path.insert(0, "../attention"); import footage

def event_times(text, n, t_end, step=0.25, gap=0.6):
    seen = [float(m[1]) for m in re.finditer(r"^# seen ([\d.]+)s", text, re.M)]
    sc = vl.parse(text); bins = np.arange(0, t_end, step); score = np.zeros(len(bins))
    for t in seen: score[min(int(t / step), len(bins) - 1)] += 1.0                         # something new appeared
    cams = [(c.at, sum(s.args[0] for s in c.steps if s.action == "pan"), sum(s.args[1] for s in c.steps if s.action == "pan"))
            for c in sc.cameras]
    for (t0, x0, y0), (t1, x1, y1) in zip(cams, cams[1:]):                                   # view turns or changes speed
        a, b = np.array([x0, y0]), np.array([x1, y1])
        if np.linalg.norm(a) + np.linalg.norm(b) > 1 and np.linalg.norm(a - b) > 0.5 * max(np.linalg.norm(a), np.linalg.norm(b)):
            score[min(int(t1 / step), len(bins) - 1)] += 1.5
    for m in re.finditer(r"^# subject not found ([\d.]+)-([\d.]+)s", text, re.M):            # subject vanished / came back
        for t in (float(m[1]), float(m[2])): score[min(int(t / step), len(bins) - 1)] += 2.0
    score = np.convolve(score, [0.5, 1, 0.5], "same")
    picks = [0.0, t_end - 0.3]                                                                 # always the start and the end
    for i in np.argsort(-score):
        if len(picks) >= n: break
        t = bins[i] + step / 2
        if all(abs(t - p) >= gap for p in picks): picks.append(t)
    while len(picks) < n:                                                                      # quiet clip: fill evenly
        t = max(np.linspace(0, t_end, 200), key=lambda x: min(abs(x - p) for p in picks)); picks.append(t)
    return sorted(picks)

def main(key, t0, vl_path, out, n):
    text = open(vl_path, encoding="utf-8").read(); sc = vl.parse(text)
    t_end = max([a.at for a in sc.anims] + [c.at for c in sc.cameras] + [1.0]) + 0.5
    ts = event_times(text, n, t_end); os.makedirs(out, exist_ok=True)
    c = cv2.VideoCapture(footage.CLIPS[key][0]); tiles = []
    for t in ts:
        c.set(cv2.CAP_PROP_POS_MSEC, (t0 + t) * 1000); ok, f = c.read()
        f = cv2.resize(f, (480, 270)) if ok else np.zeros((270, 480, 3), np.uint8)
        cv2.putText(f, f"{t:.2f}s", (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2); tiles.append(f)
    while len(tiles) % 4: tiles.append(np.zeros_like(tiles[0]))
    for k in range(0, len(tiles), 16):
        cv2.imwrite(os.path.join(out, f"h{k // 16:02d}.png"), np.vstack([np.hstack(tiles[r:r + 4]) for r in range(k, min(k + 16, len(tiles)), 4)]))
    slim = compress2.variant(text, "GDCUMS")
    keep = [l for l in slim.splitlines() if re.match(r"# (pace|\d+-\d+s: view|subject not found|motion per second)", l)]
    open(os.path.join(out, "timeline.txt"), "w", encoding="utf-8").write(
        "Keyframes were chosen where something happens (not evenly); their times are stamped on each tile.\n" + "\n".join(keep) + "\n")
    print(len(ts), "frames at", [round(t, 2) for t in ts]); print(len(keep), "timeline lines", sum(map(len, keep)) // 4, "tok")

if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4], int(sys.argv[5]))
