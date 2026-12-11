"""Labelling step (design doc Perception: a label = identity + state; Claude labels pieces it is shown, answers become
examples in MDTree). make_sheets: patches named in a VL -> numbered contact sheets for a labeller.
apply_labels: labels JSON {id: "label"} -> VL text lines (readers read text; they open few images)."""
import os, re, json, cv2, numpy as np

PAT = re.compile(r"^# patch ([\d.]+)s screen \((\d+), (\d+)\) .*?: (\S+\.png)$")

def patches(vl_path):
    out = []
    for ln in open(vl_path, encoding="utf-8"):
        m = PAT.match(ln.strip())
        if m: out.append(dict(t=float(m[1]), x=int(m[2]), y=int(m[3]), file=m[4]))
    return out

def make_sheets(vl_path, outdir, per=30, cols=6):
    d = os.path.dirname(vl_path); ps = patches(vl_path); os.makedirs(outdir, exist_ok=True); names = []
    for s in range(0, len(ps), per):
        tiles = []
        for i, p in enumerate(ps[s:s + per], s):
            src = cv2.imread(os.path.join(d, p["file"])); h, w = src.shape[:2]; sc = min(200 / w, 128 / h)
            fit = cv2.resize(src, (max(1, int(w * sc)), max(1, int(h * sc))), interpolation=cv2.INTER_AREA)
            im = np.zeros((128, 200, 3), np.uint8); im[:fit.shape[0], :fit.shape[1]] = fit       # keep aspect: text stays readable
            im = cv2.copyMakeBorder(im, 18, 0, 0, 0, cv2.BORDER_CONSTANT, value=(0, 0, 0))
            cv2.putText(im, f"#{i} {p['t']:.1f}s", (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
            tiles.append(im)
        while len(tiles) % cols: tiles.append(np.zeros_like(tiles[0]))
        fn = os.path.join(outdir, f"labelsheet_{s // per:02d}.png")
        cv2.imwrite(fn, np.vstack([np.hstack(tiles[r:r + cols]) for r in range(0, len(tiles), cols)])); names.append(fn)
    return ps, names

def apply_labels(vl_path, labels_json, out_path):
    lab = {int(k): v for k, v in json.load(open(labels_json, encoding="utf-8")).items()}
    ps = patches(vl_path); i = 0; out = []
    for ln in open(vl_path, encoding="utf-8").read().splitlines():
        if PAT.match(ln.strip()):
            p = ps[i]; txt = lab.get(i, "").strip()
            if txt and txt.lower() not in ("background", "nothing", "-"):
                out.append(f"# seen {p['t']:.2f}s screen ({p['x']}, {p['y']}): {txt}")
            i += 1
        else:
            out.append(ln)
    open(out_path, "w", encoding="utf-8").write("\n".join(out) + "\n")
    return sum(1 for l in out if l.startswith("# seen"))


def store_labels(labels_json, video_id, genre=None, about=""):
    """File what was seen into the VPU memory tree: this video's long-term facts (label vocabulary with first/last
    sighting count) and, if given, the genre's labels (vocabulary only, no times)."""
    import sys, collections
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "memory"))
    import mdtree
    lab = json.load(open(labels_json, encoding="utf-8"))
    names = collections.Counter(v.split(":")[0].strip().lower() for v in lab.values() if v.strip().lower() != "background")
    m = mdtree.Memory(); v = m.video(video_id, about)
    for name, n in names.most_common():
        v.fact(f"seen: {name} ({n}x)", keys=name)
    if genre:
        p = os.path.join(m.genre_dir(genre), "labels.md")
        old = open(p, encoding="utf-8").read() if os.path.exists(p) else f"# labels seen in {genre} videos (vocabulary)\n"
        for name in names:
            if f"- {name}\n" not in old: old += f"- {name}\n"
        open(p, "w", encoding="utf-8").write(old)
        mdtree._add_row(m.genre_dir(genre), "labels.md", f"names of things seen in {genre} videos", ", ".join(list(names)[:20]))
    return names
