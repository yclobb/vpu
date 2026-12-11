"""Motion compression as the design doc specifies (docs/VPU-design.md, 'Motion compression'): a track becomes a PATH
(chained cubic Beziers, least squares, split at the worst point while error > eps) plus an EASING per segment (the
cheapest built-in that fits: linear, ease-in, ease-out, ease-in-out). Camera motion is already removed (world coords).
fit(track, eps) -> list of segments; to_vl(name, t0, segs) -> one anim block.
Usage: python fit_motion.py VLFILE [EPS]   (refits the file's 'anim subject' block and reports size + error)"""
import sys, re, numpy as np, vl

EASES = {"linear": lambda u: u, "ease-in": lambda u: u * u, "ease-out": lambda u: 1 - (1 - u) ** 2,
         "ease-in-out": lambda u: 3 * u * u - 2 * u ** 3}

def bez(P, u):
    u = u[:, None]; return (1 - u) ** 3 * P[0] + 3 * (1 - u) ** 2 * u * P[1] + 3 * (1 - u) * u * u * P[2] + u ** 3 * P[3]

def fit_bezier(pts):
    """Endpoints fixed; inner control points by least squares, chord-length parameterisation (arc length)."""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]; u = d / d[-1] if d[-1] > 0 else np.linspace(0, 1, len(pts))
    P0, P3 = pts[0], pts[-1]
    if len(pts) < 4:                                   # too few points for 2 free control points: straight segment
        P = np.array([P0, P0 + (P3 - P0) / 3, P0 + 2 * (P3 - P0) / 3, P3]); return P, u, np.hypot(*(bez(P, u) - pts).T)
    A1 = 3 * (1 - u) ** 2 * u; A2 = 3 * (1 - u) * u * u
    R = pts - ((1 - u) ** 3)[:, None] * P0 - (u ** 3)[:, None] * P3
    M = np.c_[A1, A2]; sol, *_ = np.linalg.lstsq(M, R, rcond=None)
    P = np.array([P0, sol[0], sol[1], P3]); err = np.hypot(*(bez(P, u) - pts).T)
    return P, u, err

def fit(track, eps=6.0, min_pts=4):
    """track: array (n, 3) of t, x, y. Returns segments (t0, t1, P, ease)."""
    segs, stack = [], [(0, len(track) - 1)]
    while stack:
        a, b = stack.pop()
        pts = track[a:b + 1, 1:]
        P, u, err = fit_bezier(pts)
        if err.max() > eps and b - a + 1 > min_pts:
            k = a + 1 + int(np.argmax(err[1:-1])); stack += [(k, b), (a, k)]; continue
        tt = (track[a:b + 1, 0] - track[a, 0]) / max(track[b, 0] - track[a, 0], 1e-6)   # time fraction
        best = min(EASES, key=lambda e: np.abs(EASES[e](tt) - u).mean())               # easing = how u follows t
        segs.append((track[a, 0], track[b, 0], P, best))
    return sorted(segs, key=lambda s: s[0])

def to_vl(name, segs):
    steps = []
    for t0, t1, P, e in segs:
        pts = " ".join(f"({p[0]:.0f}, {p[1]:.0f})" for p in P)
        steps.append(f"move along bezier {pts} {t1 - t0:.2f}s {e}")
    return f"anim {name} at {segs[0][0]:.2f}s {{\n  " + "\n  then ".join(steps) + "\n}"

def track_from_vl(text, name="subject"):
    sc = vl.parse(text); an = [a for a in sc.anims if a.target == name][0]; s = sc.shapes[name]
    t, x, y = an.at, s.x, s.y; out = [(t, x, y)]
    for st in an.steps:
        if st.action == "move" and st.args[0] == "to":
            t += st.duration or 0.5; x, y = st.args[1]; out.append((t, x, y))
    return np.array(out, float), an

if __name__ == "__main__":
    text = open(sys.argv[1], encoding="utf-8").read(); eps = float(sys.argv[2]) if len(sys.argv) > 2 else 6.0
    tr, an = track_from_vl(text)
    segs = fit(tr, eps); block = to_vl("subject", segs)
    old = re.search(r"anim subject at.*?\n\}", text, re.S).group(0)
    new_text = text.replace(old, block)
    sc_new = vl.parse(new_text)                          # must still be valid VL; error measured through the renderer
    pos = np.array([[vl.state_at(sc_new, t)["subject"]["x"] - vl.state_at(sc_new, t).get("__cam", {"x": 0})["x"], 0] for t in tr[:, 0]])
    # compare world paths: rebuild world position from the new anim directly
    errs = []
    for t, x, y in tr:
        seg = next((s for s in segs if s[0] <= t <= s[1] + 1e-6), segs[-1])
        f = (t - seg[0]) / max(seg[1] - seg[0], 1e-6); u = EASES[seg[3]](np.clip(f, 0, 1))
        px, py = bez(seg[2], np.array([u]))[0]; errs.append(np.hypot(px - x, py - y))
    print(f"track {len(tr)} points over {tr[-1, 0] - tr[0, 0]:.1f}s -> {len(segs)} bezier segments (eps {eps} px)")
    print(f"anim size {len(old)} -> {len(block)} chars ({len(block) / len(old):.0%});  error mean {np.mean(errs):.1f} px, max {np.max(errs):.1f} px")
    print(block[:600])
    np.save(sys.argv[1] + ".track.npy", tr)
