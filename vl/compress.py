"""Compact VL: replace the per-shape listing (box + anim lines, ~90% of a VL) with one summary line per second:
how many shapes are visible, their main colours, where on screen, how many are new. Keeps every comment line
(seen-labels, pace, subject legend), the camera and the subject. General: no game words.
Usage: python compress.py IN.vl OUT.vl"""
import sys, colorsys, numpy as np, vl


def colour_name(hexc):
    if not hexc or not hexc.startswith("#") or len(hexc) < 7: return "grey"
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if l < 0.12: return "black"
    if l > 0.88: return "white"
    if s < 0.2: return "grey"
    h *= 360
    for lim, n in ((15, "red"), (40, "orange"), (65, "yellow"), (160, "green"), (195, "cyan"), (255, "blue"),
                   (290, "purple"), (335, "pink"), (361, "red")):
        if h < lim: return n


def summary(scene, t0, t1, keep=("subject",)):
    lines, prev = [], set()
    for t in np.arange(np.floor(t0), t1, 1.0):
        st = vl.state_at(scene, t + 0.5)
        vis = {n: s for n, s in st.items() if n not in keep and n != "bg" and (1 if s.get("opacity") is None else s["opacity"]) > 0.05
               and s["x"] + s["w"] > 0 and s["x"] < 480 and s["y"] + s["h"] > 0 and s["y"] < 300}
        if not vis: lines.append(f"# shapes {t:.0f}-{t + 1:.0f}s: none visible"); prev = set(); continue
        cols = {}
        for s in vis.values(): cols[colour_name(s["fill"])] = cols.get(colour_name(s["fill"]), 0) + 1
        top = ", ".join(f"{c} {k}" for c, k in sorted(cols.items(), key=lambda x: -x[1])[:3])
        ys = np.array([s["y"] + s["h"] / 2 for s in vis.values()])
        band = ["top", "middle", "bottom"][int(np.argmax(np.histogram(ys, [-1e9, 100, 200, 1e9])[0]))]
        big = sum(s["w"] * s["h"] > 2000 for s in vis.values())
        new = len(set(vis) - prev); prev = set(vis)
        lines.append(f"# shapes {t:.0f}-{t + 1:.0f}s: {len(vis)} visible ({top}), mostly {band} of screen, "
                     f"{big} large, {new} new")
    return lines


def compress(text, keep=("subject",)):
    scene = vl.parse(text)
    out, skip, depth = [], False, 0
    for ln in text.splitlines():
        w = ln.split()
        if not skip and w and w[0] in ("box", "circle", "line", "tri", "poly", "text", "anim", "repeat") and len(w) > 1 \
                and w[1] not in keep and not ln.startswith("#"):
            skip = True; depth = 0
        if skip:
            depth += ln.count("{") - ln.count("}")
            if depth <= 0 and not (ln.rstrip().endswith("{")): skip = False
            continue
        if ln.lstrip().startswith("then") and out and out[-1] == "__dropped__": continue
        out.append(ln)
    t1 = max([a.at for a in scene.anims] + [c.at for c in scene.cameras] + [1.0]) + 1
    return "\n".join(out) + "\n# --- shape summary (one line per second; individual shapes omitted) ---\n" + \
        "\n".join(summary(scene, 0.0, t1, keep)) + "\n"


if __name__ == "__main__":
    src = open(sys.argv[1], encoding="utf-8").read(); out = compress(src)
    open(sys.argv[2], "w", encoding="utf-8").write(out)
    print(f"{len(src)} -> {len(out)} chars ({len(out) / len(src):.0%})")
