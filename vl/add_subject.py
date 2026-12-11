"""Append the camera's subject to an animated VL program: one shape named `subject`, its path (world coords),
its shape states (unsupervised) as `state sK`, and a legend in plain shape words. General: no game knowledge."""
import cv2, numpy as np, vl, player as P

def state_words(c, streak):
    asp, sol, size = c
    w = ["wide" if asp > 1.4 else "tall" if asp < 0.7 else "about square",
         "jagged/spiky outline" if sol < 0.65 else "solid compact outline", f"size ~{size * 30:.0f}px"]
    if streak > 0.1: w.append("leaves a bright straight streak behind it")
    return ", ".join(w)

def add_subject(prog, frames, times, fill_default="#808080"):
    per = P.find_subject(frames, link=60)
    if all(b is None for b in per): return prog          # no followed subject found: VL without one
    lab, cen = P.states(per)
    probe = vl.parse(prog + "\nbox __probe at (0, 0) size 1x1")
    streak = {}
    lines, keys = [], []
    for f, t, b, l in zip(frames, times, per, lab):
        if b is None: continue
        cam = vl.state_at(probe, t)["__probe"]
        wx, wy = b["x"] - cam["x"], b["y"] - cam["y"]
        keys.append((t, wx, wy, b["w"], b["h"], l))
        # bright low-saturation pixels in a strip on the side the subject came from (opposite to its world motion)
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); y0, y1 = max(b["y"] - 20, 0), b["y"] + b["h"] + 20
        # the side it came from = opposite its world motion (camera pan direction), not an assumed side
        cam_dx = vl.state_at(probe, t + 0.1)["__probe"]["x"] - cam["x"]
        side = hsv[y0:y1, max(b["x"] - 50, 0):b["x"]] if cam_dx <= 0 else hsv[y0:y1, b["x"] + b["w"]:b["x"] + b["w"] + 50]
        if side.size: streak.setdefault(l, []).append(((side[..., 1] < 60) & (side[..., 2] > 220)).mean())
    if not keys: return prog
    b0 = next(b for b in per if b is not None)
    hsv0 = cv2.cvtColor(np.uint8([[[0, 0, 0]]]), cv2.COLOR_BGR2HSV)
    t0, x0, y0, w0, h0, l0 = keys[0]
    out = [f"# subject = the object the camera follows (stable on screen, moves itself). Its shape states:"]
    for k, c in enumerate(cen):
        out.append(f"#   s{k}: {state_words(c, np.mean(streak.get(k, [0])))}")
    # gaps: stretches where no subject was found (hidden, gone, off screen) -- the anim below interpolates across them
    run = None
    for t, b in list(zip(times, per)) + [(times[-1] + 1e9, "end")]:
        if b is None and run is None: run = t
        elif b is not None and run is not None:
            if min(t, times[-1]) - run >= 0.5: out.append(f"# subject not found {run:.1f}-{min(t, times[-1]):.1f}s (hidden, gone or off screen)")
            run = None
    i0 = next(i for i, b in enumerate(per) if b is not None)     # colour from the frame the box was found in
    crop = frames[i0][b0['y']:b0['y'] + b0['h'], b0['x']:b0['x'] + b0['w']]
    m = b0['mask'] if b0['mask'].shape == (b0['h'], b0['w']) else b0['mask'][b0['y']:b0['y'] + b0['h'], b0['x']:b0['x'] + b0['w']]
    px = crop[m[:crop.shape[0], :crop.shape[1]].astype(bool)] if crop.size else crop.reshape(-1, 3)
    col = np.clip(px.mean(0), 0, 255).astype(int) if len(px) else np.array([128, 128, 128])   # empty crop -> neutral grey
    out.append(f"box subject at ({x0:.0f}, {y0:.0f}) size {w0}x{h0} fill #{col[2]:02X}{col[1]:02X}{col[0]:02X} state s{l0}")
    steps, last_l, last_t = [], l0, t0
    for t, wx, wy, w, h, l in keys[1:]:
        steps.append(f"  move to ({wx:.0f}, {wy:.0f}) {t - last_t:.2f}s linear")
        if l != last_l:
            steps.append(f"  with state s{l} {t - last_t:.2f}s")   # explicit duration: a bare state step defaults to 0.5 s and delays the whole path
            last_l = l
        last_t = t
    out.append(f"anim subject at {t0:.2f}s {{\n" + "\n  then ".join(s.strip() if i == 0 else s.strip() for i, s in enumerate(steps)).replace("\n  then with", " with") + "\n}")
    return prog + "\n" + "\n".join(out)
