"""Format variants for the reader (B1). Starts from compress.compress (per-shape listing -> per-second summary) and
then reshapes what is left. General: no game words. Flags (any subset of the letters):
  G  group labels: one line per time step  "# 0.50s: label @(x,y); label @(x,y)"   (drops per-line boilerplate)
  D  dedupe: drop a label whose text was already seen within DEDUPE_S seconds within DEDUPE_PX pixels
  C  camera: replace per-step camera lines with one "# view T-T+1s: moves ..." line per second
  S  drop the per-second shape summary lines
  W  positions as words (upper-left ... lower-right) instead of pixel coordinates in labels and the subject timeline
  O  objects index: each distinct labelled thing once (same words + same WORLD position = same thing), first/last seen
  M  motion in words: per second, which way the VIEW travels (from the camera pans) and which way the followed object
     moves ON SCREEN (from its timeline), e.g. "view travels right fast, rises; object moves up-right on screen"
  U  subject as a readable timeline: "# subject 0.5s: screen (x,y) state sN" every 0.5 s (replaces box/anim subject)
Usage: python compress2.py IN.vl OUT.txt FLAGS     (OUT is for readers; it is no longer parseable VL when C or G is on)"""
import sys, re, collections, compress, vl

DEDUPE_S, DEDUPE_PX = 1.0, 40
SEEN = re.compile(r"^# seen ([\d.]+)s screen \((-?\d+), (-?\d+)\): (.*)$")
CAM = re.compile(r"^camera at ([\d.]+)s ([\d.]+)s \w+ \{ pan \((-?[\d.]+), (-?[\d.]+)\) \}$")


def _where(x, y, w=480, h=300):
    v = "upper" if y < h / 3 else ("lower" if y > 2 * h / 3 else "mid")
    u = "left" if x < w / 3 else ("right" if x > 2 * w / 3 else "centre")
    return "centre" if (v, u) == ("mid", "centre") else f"{v}-{u}"


def _norm(label):
    return re.sub(r"\(partial\)|[^a-z ]", "", label.lower()).split()


def variant(full_text, flags):
    text = compress.compress(full_text)
    lines = text.splitlines()
    seen = [(float(m[1]), int(m[2]), int(m[3]), m[4]) for l in lines if (m := SEEN.match(l))]
    cams = [(float(m[1]), float(m[2]), float(m[3]), float(m[4])) for l in lines if (m := CAM.match(l))]
    out = [l for l in lines if not SEEN.match(l) and not (("C" in flags) and CAM.match(l))
           and not (("S" in flags) and l.startswith("# shapes"))
           and not (("S" in flags) and l.startswith("# --- shape summary"))]
    if "D" in flags:
        kept = []
        for t, x, y, lab in seen:
            words = set(_norm(lab))
            dup = any(abs(t - t2) <= DEDUPE_S and abs(x - x2) + abs(y - y2) <= DEDUPE_PX and words and
                      len(words & set(_norm(l2))) / len(words) >= 0.8 for t2, x2, y2, l2 in kept[-30:])
            if not dup: kept.append((t, x, y, lab))
        seen = kept
    if "G" in flags:
        by_t = collections.OrderedDict()
        for t, x, y, lab in seen: by_t.setdefault(t, []).append(f"{lab} @{_where(x, y)}" if "W" in flags else f"{lab} @({x},{y})")
        lab_lines = [("# seen (where on screen; " if "W" in flags else "# seen (screen x,y of 480x300; ") + "'(partial)' = cut off at the patch edge):"] + \
                    [f"# {t:.2f}s: " + "; ".join(v) for t, v in by_t.items()]
    else:
        lab_lines = [f"# seen {t:.2f}s screen ({x}, {y}): {lab}" for t, x, y, lab in seen]
    if "C" in flags and cams:
        per = collections.defaultdict(lambda: [0.0, 0.0])
        for t, d, dx, dy in cams:
            per[int(t)][0] += dx; per[int(t)][1] += dy
        cam_lines = ["# view motion per second (camera pan in px; negative x = scenery moves left = view travels right):"]
        for s in sorted(per):
            dx, dy = per[s]
            cam_lines.append(f"# view {s}-{s + 1}s: pan ({dx:.0f}, {dy:.0f})")
        out += cam_lines
    if "M" in flags:
        sc = vl.parse(full_text); t_end = max([a.at for a in sc.anims] + [c.at for c in sc.cameras] + [1.0]) + 1
        def cam_at(t):
            c = [0.0, 0.0]
            for cc in sc.cameras:
                f = min(max((t - cc.at) / max(cc.duration or 0.5, 1e-9), 0.0), 1.0)
                for st in cc.steps:
                    if st.action == "pan": c[0] += st.args[0] * f; c[1] += st.args[1] * f
            return c
        def dirw(dx, dy, still=15):
            h = "" if abs(dx) < still else ("right" if dx > 0 else "left")
            v = "" if abs(dy) < still else ("down" if dy > 0 else "up")
            return "-".join(x for x in (v, h) if x) or "still"
        mot = ["# motion per second in words (view = where the camera travels through the scene; object = the followed object's movement on the screen):"]
        has_sub = "subject" in sc.shapes
        for k in range(int(t_end)):
            c0, c1 = cam_at(k), cam_at(k + 1)
            vdx, vdy = -(c1[0] - c0[0]), -(c1[1] - c0[1])          # pan moves the scenery; the view travels the opposite way
            sp = (vdx ** 2 + vdy ** 2) ** 0.5
            line = f"# {k}-{k + 1}s: view travels {dirw(vdx, vdy)}" + (f" ({'fast' if sp > 300 else 'slow' if sp < 80 else 'medium'})" if sp >= 15 else "")
            if has_sub:
                a0, a1 = vl.state_at(sc, k)["subject"], vl.state_at(sc, k + 1)["subject"]
                line += f"; object moves {dirw(a1['x'] - a0['x'], a1['y'] - a0['y'], 10)} on screen (to screen {a1['x'] + a1['w'] / 2:.0f},{a1['y'] + a1['h'] / 2:.0f})"
            mot.append(line)
        out += mot
    if "U" in flags:
        sc = vl.parse(full_text)
        if "subject" in sc.shapes:
            t_end = max([a.at for a in sc.anims] + [c.at for c in sc.cameras] + [1.0]) + 1
            sub, depth, keep = [], 0, []
            for l in out:      # drop the subject box + its anim block
                w = l.split()
                if depth == 0 and len(w) > 1 and w[0] in ("box", "anim") and w[1] == "subject":
                    depth = l.count("{") - l.count("}"); continue
                if depth > 0:
                    depth += l.count("{") - l.count("}"); continue
                keep.append(l)
            out = keep
            sub.append("# subject timeline (screen position of the followed object, 480x300; state = shape state above):")
            t = 0.0; prev = None
            while t < t_end:
                st = vl.state_at(sc, t)["subject"]
                cur = (round(st["x"] + st["w"] / 2), round(st["y"] + st["h"] / 2), st["state"])
                if cur != prev and -50 < cur[0] < 530 and -50 < cur[1] < 350:
                    pos = _where(cur[0], cur[1]) if "W" in flags else f"screen ({cur[0]},{cur[1]})"
                    sub.append(f"# subject {t:.1f}s: {pos} state {cur[2]}")
                prev = cur; t = round(t + 0.5, 2)
            out += sub
    if "O" in flags and seen:
        sc = vl.parse(full_text)
        def cam_at(t):
            c = [0.0, 0.0]
            for cc in sc.cameras:
                f = min(max((t - cc.at) / max(cc.duration or 0.5, 1e-9), 0.0), 1.0)
                for st in cc.steps:
                    if st.action == "pan": c[0] += st.args[0] * f; c[1] += st.args[1] * f
            return c
        objs = []   # [words, wx, wy, first, last, label]
        for t, x, y, lab in sorted(seen):
            words = set(_norm(lab)) - {"partial"}
            if not words: continue
            cx, cy = cam_at(t); wx, wy = x - cx, y - cy
            for o in objs:
                if abs(o[1] - wx) < 80 and abs(o[2] - wy) < 80 and len(words & o[0]) / max(len(words | o[0]), 1) >= 0.4:
                    o[4] = t; o[1] = (o[1] + wx) / 2; o[2] = (o[2] + wy) / 2
                    if "(partial)" in o[5] and "(partial)" not in lab: o[5] = lab
                    break
            else: objs.append([words, wx, wy, t, t, lab])
        lab_lines = [f"# objects index ({len(objs)} distinct things; same words at the same world place = one thing; world x grows to the right):"] + \
                    [f"# obj {i + 1}: {o[5]} (first {o[3]:.1f}s, last {o[4]:.1f}s, world x {o[1]:.0f})" for i, o in enumerate(objs)] + lab_lines
    return "\n".join(out + lab_lines) + "\n"


if __name__ == "__main__":
    src = open(sys.argv[1], encoding="utf-8").read(); res = variant(src, sys.argv[3] if len(sys.argv) > 3 else "")
    open(sys.argv[2], "w", encoding="utf-8").write(res)
    print(f"{sys.argv[3] if len(sys.argv) > 3 else '-':5s} {len(src)} -> {len(res)} chars (~{len(res) / 4:.0f} tok)")
