"""Object types: say WHAT KIND each shape is, generally (no game knowledge), so a reader can name things.

1. For every shape in the program (except bg/subject), crop it from the frames where it is on screen
   (screen box from vl.state_at, camera included).
2. Appearance descriptor = mean of subject_selftrain.feat over its crops (hue histogram, edge orientations,
   log size, aspect, brightness, saturation) + how much its look changes over time (crop-to-crop difference
   with the box held still = spinning / pulsing).
3. k-means on the standardised descriptors, k by elbow; each cluster is a type tN.
4. Tag every shape line with `state tN`, and write a legend: count, size range, motion (static / moves),
   look over time (steady / changes), and one representative patch (crop x2, max 64x64) as a texture ref
   Claude can look at (design doc: texture ref = stored patch)."""
import os, re, cv2, numpy as np, vl
from subject_selftrain import feat

SKIP = {"bg", "subject"}
MAX_CROPS = 6


def _screen_crops(sc, frames, times, name, moving):
    H, W = frames[0].shape[:2]
    crops = []
    idx = np.linspace(0, len(frames) - 1, min(len(frames), 60)).astype(int)
    for i in idx:
        s = vl.state_at(sc, times[i])[name]
        if s["opacity"] <= 0.05:
            continue
        x0, y0 = int(round(min(s["x"], s["x"] + s["w"]))), int(round(min(s["y"], s["y"] + s["h"])))
        w, h = int(round(abs(s["w"]))), int(round(abs(s["h"])))
        if w < 3 or h < 3:
            continue
        cx0, cy0, cx1, cy1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
        if cx1 - cx0 < 3 or cy1 - cy0 < 3 or (cx1 - cx0) * (cy1 - cy0) < 0.7 * w * h:       # mostly off screen: not a fair look
            continue
        crops.append((i, frames[i][cy0:cy1, cx0:cx1].copy()))
    if len(crops) > MAX_CROPS:
        crops = [crops[j] for j in np.linspace(0, len(crops) - 1, MAX_CROPS).astype(int)]
    return crops


def _look_change(crops):
    """Mean difference between consecutive crops (same size): a static-looking thing ~ small; spinning ~ large."""
    if len(crops) < 2:
        return 0.0
    g = [cv2.resize(cv2.cvtColor(c, cv2.COLOR_BGR2GRAY), (16, 16), interpolation=cv2.INTER_AREA).astype(float) for _, c in crops]
    return float(np.mean([np.abs(a - b).mean() for a, b in zip(g[:-1], g[1:])]) / 255.0)


def _kmeans(Z, k, it=50, seed=0):
    rng = np.random.default_rng(seed)
    C = Z[rng.choice(len(Z), k, replace=False)]
    for _ in range(it):
        lab = np.argmin(((Z[:, None] - C[None]) ** 2).sum(2), 1)
        newC = np.array([Z[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(k)])
        if np.allclose(newC, C):
            break
        C = newC
    inertia = float(((Z - C[lab]) ** 2).sum())
    return lab, C, inertia


def cluster(X, kmax=12):
    """k by mean silhouette over k = 2..kmax (inertia elbow picked k = 1 in 25 dimensions). Best of 4 seeds per k."""
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = (X - mu) / sd
    n = len(Z)
    if n <= 3:
        return np.zeros(n, int), Z
    D = np.sqrt(((Z[:, None] - Z[None]) ** 2).sum(2))
    best = (-2, np.zeros(n, int))
    for k in range(2, min(kmax, n - 1) + 1):
        lab = min((_kmeans(Z, k, seed=s) for s in range(4)), key=lambda r: r[2])[0]
        ks = [j for j in set(lab)]
        if len(ks) < 2:
            continue
        cnt = np.array([(lab == j).sum() for j in range(k)])
        sums = np.stack([D[:, lab == j].sum(1) for j in range(k)], 1)      # n x k
        own = cnt[lab]
        a = sums[np.arange(n), lab] / np.maximum(own - 1, 1)
        mean_other = sums / np.maximum(cnt, 1)
        mean_other[np.arange(n), lab] = np.inf
        mean_other[:, cnt == 0] = np.inf
        b = mean_other.min(1)
        sil = float(np.mean((b - a) / np.maximum(np.maximum(a, b), 1e-9)))
        if sil > best[0]:
            best = (sil, lab)
    return best[1], Z


def add_types(prog, frames, times, outdir, stem):
    sc = vl.parse(prog)
    moving = {a.target for a in sc.anims if any(s.action == "move" for s in a.steps)}
    names, X, crops_of, info = [], [], {}, {}
    for n in sc.order:
        s = sc.shapes[n]
        if n in SKIP or s.kind not in ("box", "circle", "poly"):
            continue
        crops = _screen_crops(sc, frames, times, n, n in moving)
        if not crops:
            continue
        F = []
        for i, c in crops:
            h, w = c.shape[:2]
            F.append(feat(c, dict(x=0, y=0, w=w, h=h)))
        f = np.mean(F, 0)
        change = _look_change(crops)
        names.append(n); X.append(np.concatenate([f, [change * 10]])); crops_of[n] = crops
        info[n] = dict(w=abs(s.w), h=abs(s.h), moving=n in moving, change=change)
    if len(names) < 2:
        return prog
    lab, Z = cluster(np.array(X))
    # order types by count (t0 = most common)
    order = [j for j, _ in sorted(((j, (lab == j).sum()) for j in set(lab)), key=lambda x: -x[1])]
    tid = {j: k for k, j in enumerate(order)}
    type_of = {n: tid[l] for n, l in zip(names, lab)}
    # tag shape lines
    out = []
    for ln in prog.splitlines():
        m = re.match(r"^(box|circle|poly)\s+(\S+)\s", ln)
        if m and m.group(2) in type_of and " state " not in ln:
            cm = re.search(r"\s#(?![0-9A-Fa-f]{6})", ln)         # a trailing comment, not a #RRGGBB colour
            code, com = (ln[:cm.start()], ln[cm.start():]) if cm else (ln, "")
            ln = code.rstrip() + f" state t{type_of[m.group(2)]}" + com
        out.append(ln)
    # legend
    leg = ["# object types (clustered by appearance across the clip; shapes carry `state tN`). Per type:",
           "#   count, size range, motion, look over time, and a patch image of a typical member"]
    for j in order:
        k = tid[j]
        mem = [n for n in names if type_of[n] == k]
        W = [info[n]["w"] for n in mem]; Hh = [info[n]["h"] for n in mem]
        nm = sum(info[n]["moving"] for n in mem)
        ch = float(np.median([info[n]["change"] for n in mem]))
        idx = [names.index(n) for n in mem]
        cen = Z[idx].mean(0)
        rep = mem[int(np.argmin(((Z[idx] - cen) ** 2).sum(1)))]
        _, crop = crops_of[rep][len(crops_of[rep]) // 2]
        h, w = crop.shape[:2]
        sc2 = min(2.0, 64.0 / max(w, h))
        patch = cv2.resize(crop, (max(1, int(w * sc2)), max(1, int(h * sc2))), interpolation=cv2.INTER_NEAREST)
        fn = f"{stem}_type{k}.png"
        cv2.imwrite(os.path.join(outdir, fn), patch)
        motion = "static" if nm == 0 else ("moves" if nm == len(mem) else f"{nm}/{len(mem)} move")
        look = "changes look over time (spins/pulses)" if ch > 0.12 else "steady look"
        leg.append(f"# t{k}: {len(mem)} shapes, size {min(W):.0f}-{max(W):.0f} x {min(Hh):.0f}-{max(Hh):.0f}, {motion}, {look}; e.g. {rep}")
        leg.append(f"# patch t{k}: {fn}")
    return "\n".join(out) + "\n" + "\n".join(leg)
