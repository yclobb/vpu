"""Render-back fixes (design doc rule: a VL must render back and be compared with its source). Clip-independent:
1. bands(): the background as horizontal colour bands (sky gradients, horizon, floor), re-tinted when they change.
   Measured 12-11 (B3): a flat one-colour background was the biggest render error; per-row colour alone beat the full
   VL on both SuperTux (17.2 vs 33.8) and GD dev1113 (11.4 vs 27.7).
2. prune(): keep a shape only if drawing it lowers the error inside its own box on the frames where it is visible
   (against the band background). Shapes that make the picture worse (misplaced, stale) say something false.
No thresholds tuned to a clip: band count is a resolution, the keep rule is "helps or not"."""
import numpy as np, vl

NB = 15          # bands (20 px each at 300 px height)
STEP = 1.0       # seconds between band colour checks
RETINT = 12.0    # mean colour change (of 255) that counts as a new band colour


def _hex(c):
    b, g, r = [int(round(v)) for v in c]
    return f"#{r:02X}{g:02X}{b:02X}"


def _band_cols(f):
    H = f.shape[0]; e = np.linspace(0, H, NB + 1).astype(int)
    return np.array([np.median(f[e[i]:e[i + 1]].reshape(-1, 3), 0) for i in range(NB)])


def bands(prog, frames, times):
    sc = vl.parse(prog); bg = sc.shapes["bg"]; H = frames[0].shape[0]; bh = H / NB
    picks = []; last = -1e9
    for f, t in zip(frames, times):
        if t - last >= STEP and f.std() > 4: picks.append((t, _band_cols(f.astype(np.float32)))); last = t
    if not picks: return prog
    lines, anims = [], []
    for i in range(NB):
        cur = picks[0][1][i]
        lines.append(f"box band{i} at ({bg.x:.0f}, {i * bh:.0f}) size {bg.w:.0f}x{bh:.0f} fill {_hex(cur)}")
        for t, cols in picks[1:]:
            if np.abs(cols[i] - cur).mean() > RETINT:
                cur = cols[i]; anims.append(f"anim band{i} at {t:.2f}s {{ tint to {_hex(cur)} 0.01s }}")
    out = []
    for ln in prog.splitlines():
        out.append(ln)
        if ln.startswith("box bg "): out.extend(["# background: horizontal colour bands (screen rows), re-tinted when they change"] + lines)
    # anims after the last anim/camera line keeps the file order (shapes, camera, anims)
    return "\n".join(out) + "\n" + "\n".join(anims) + "\n"


def prune(prog, frames, times, keep=("bg", "subject")):
    """drop shapes whose drawing raises the error inside their own box (vs the background without them)"""
    sc = vl.parse(prog); idx = list(range(0, len(frames), max(1, len(frames) // 60)))   # ~60 sample frames
    gain = {n: [0.0, 0] for n in sc.shapes if n not in keep and not n.startswith("band")}
    nob = vl.parse(prog); nob.order = [n for n in nob.order if n == "bg" or n.startswith("band")]
    for i in idx:
        f = frames[i].astype(np.float32); t = times[i]
        base = np.array(vl.render(nob, (f.shape[1], f.shape[0]), t=t).convert("RGB"))[:, :, ::-1].astype(np.float32)
        full = np.array(vl.render(sc, (f.shape[1], f.shape[0]), t=t).convert("RGB"))[:, :, ::-1].astype(np.float32)
        st = vl.state_at(sc, t)
        for n in gain:
            s = st.get(n)
            if not s or (s.get("opacity") if s.get("opacity") is not None else 1) < 0.05: continue
            x0, y0 = int(max(s["x"], 0)), int(max(s["y"], 0)); x1, y1 = int(min(s["x"] + s["w"], f.shape[1])), int(min(s["y"] + s["h"], f.shape[0]))
            if x1 - x0 < 2 or y1 - y0 < 2: continue
            reg = f[y0:y1, x0:x1]   # real geometry (triangles, circles, strokes): the full render vs bands only, in its box
            gain[n][0] += float(np.abs(base[y0:y1, x0:x1] - reg).mean() - np.abs(full[y0:y1, x0:x1] - reg).mean()) * (x1 - x0) * (y1 - y0)
            gain[n][1] += 1
    drop = {n for n, (g, k) in gain.items() if k and g < 0}
    out, skip = [], False
    for ln in prog.splitlines():
        w = ln.split()
        if len(w) > 1 and w[0] in ("box", "circle", "tri", "poly", "line", "text") and w[1] in drop: continue
        if len(w) > 1 and w[0] == "anim" and w[1] in drop: continue
        out.append(ln)
    return "\n".join(out) + "\n", len(drop), len(gain)
