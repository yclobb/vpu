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
    lo, hi = pts.min(0), pts.max(0); pad = 0.25 * (hi - lo) + 2
    P = np.array([P0, np.clip(sol[0], lo - pad, hi + pad), np.clip(sol[1], lo - pad, hi + pad), P3])
    err = np.hypot(*(bez(P, u) - pts).T)   # (inner control points clipped: no fly-away loops)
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


# ---- hops (Lucas 12-11: "x linear, y like |sin x|"): x and y as separate, ADDITIVE moves (VL 'move by ... with ...')
def _hop_fit(seg):
    """x(t), base y(t) linear; arcs = -h*|sin(k*pi*f)|. Best k in 1..8 by least squares. Returns (err, k, dx, dy, h)."""
    t = seg[:, 0]; f = (t - t[0]) / max(t[-1] - t[0], 1e-6)
    ex = seg[:, 1] - (seg[0, 1] + (seg[-1, 1] - seg[0, 1]) * f)
    best = None
    for k in range(1, 9):
        if (t[-1] - t[0]) / k < 0.3: break                             # an arc shorter than 0.3 s is noise, not a hop
        s = np.abs(np.sin(k * np.pi * f)); base = seg[0, 2] + (seg[-1, 2] - seg[0, 2]) * f
        h = float(np.dot(base - seg[:, 2], s) / max(np.dot(s, s), 1e-9))
        if h < 8: continue                                              # not a real hop
        ey = seg[:, 2] - (base - h * s); err = float(np.max(np.hypot(ex, ey)))
        if best is None or err < best[0]: best = (err, k, seg[-1, 1] - seg[0, 1], seg[-1, 2] - seg[0, 2], h)
    return best

def fit_mixed(track, eps=8.0, min_dur=0.6):
    """Greedy: from each point take the LONGEST window that a hop run fits within eps; else bezier up to the next hop."""
    out, i, n, pending = [], 0, len(track), None
    while i < n - 1:
        best_j, best = None, None
        for j in range(n - 1, i + 3, -1):
            if track[j, 0] - track[i, 0] < min_dur: break
            r = _hop_fit(track[i:j + 1])
            if r and r[0] <= eps: best_j, best = j, r; break
        if best is None:
            pending = i if pending is None else pending; i += 1; continue
        if pending is not None and i - pending >= 1:
            out += [("bez",) + s for s in fit(track[pending:i + 1], eps)]
        out.append(("hop", track[i, 0], track[best_j, 0]) + best[1:]); pending = None; i = best_j
    if pending is not None: out += [("bez",) + s for s in fit(track[pending:], eps)]
    return out

def mixed_to_vl(name, parts):
    eases = sorted({p[3] for p in parts if p[0] == "hop"})
    parts = [p for k, p in enumerate(parts) if not (p[0] == "tp" and k == 0)] or parts
    head = [f"ease hop{k} = abs(sin(x)) from 0 to {k * np.pi:.5f}" for k in eases]
    steps = []
    for p in parts:
        if p[0] == "tp":
            gap = max(p[2] - p[1], 0.02)       # stay put for the gap, then appear at the new place (no drawn curve)
            steps.append(f"wait {gap - 0.01:.2f}s then move to ({p[3]:.0f}, {p[4]:.0f}) 0.01s linear"); continue
        if p[0] == "hop":
            _, t0, t1, k, dx, dy, h = p; d = t1 - t0
            steps.append(f"move by ({dx:.0f}, {dy:.0f}) {d:.2f}s linear with move by (0, {-h:.0f}) {d:.2f}s hop{k}")
        else:
            _, t0, t1, P, e = p; pts = " ".join(f"({q[0]:.0f}, {q[1]:.0f})" for q in P)
            steps.append(f"move along bezier {pts} {t1 - t0:.2f}s {e}")
    return "\n".join(head), f"anim {name} at {parts[0][1]:.2f}s {{\n  " + "\n  then ".join(steps) + "\n}"


def fit_pieces(track, eps=8.0, leap=60.0):
    """Cut the track where it LEAPS (> leap px between samples = the tracker switched objects / the thing vanished):
    never draw a curve between two different things. Each piece is fitted on its own; joins are instant teleports."""
    jumps = np.where(np.hypot(*np.diff(track[:, 1:], axis=0).T) > leap)[0]
    cuts = [0] + list(jumps + 1) + [len(track)]
    parts = []
    for a, b in zip(cuts, cuts[1:]):
        piece = track[a:b]
        if len(piece) < 2: parts.append(("tp", piece[0, 0], piece[0, 0], piece[0, 1], piece[0, 2])); continue
        if parts: parts.append(("tp", track[a - 1, 0], piece[0, 0], piece[0, 1], piece[0, 2]))   # spans the real time gap
        parts += fit_mixed(piece, eps)
    return parts, len(jumps)
