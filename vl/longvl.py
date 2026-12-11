"""Long-video VL at a fixed token budget: one line per second = how the view moves (words) + only things NEWLY seen
that second (first appearance of a label at a new place), plus pace lines. Chunks are joined with absolute times.
Usage: python longvl.py OUT.txt BUDGET_TOK CHUNK.vl:START ..."""
import sys, re, vl, compress2

SEEN = re.compile(r"^# seen ([\d.]+)s screen \((-?\d+), (-?\d+)\): (.*)$")

def chunk_lines(text, off):
    sc = vl.parse(text); t_end = max([a.at for a in sc.anims] + [c.at for c in sc.cameras] + [1.0]) + 0.5
    mot = {}
    for l in compress2.variant(text, "M").splitlines():
        m = re.match(r"# (\d+)-(\d+)s: view travels ([^;(]+)(\([a-z]+\))?", l)
        if m: mot[int(m[1])] = (m[3].strip() + (" " + m[4] if m[4] else "")).strip()
    new = {}; known = []
    for ln in text.splitlines():
        m = SEEN.match(ln)
        if not m: continue
        t, lab = float(m[1]), re.sub(r"\s+", " ", m[4]).strip()
        if lab.lower().startswith("background"): continue
        words = set(compress2._norm(lab)) - {"partial"}
        if not words or any(len(words & k) / len(words | k) >= 0.5 for k in known): continue
        known.append(words); new.setdefault(int(t), []).append(lab[:60])
    pace = [re.sub(r"(\d+)-(\d+)s", lambda m: f"{int(m[1]) + off:.0f}-{int(m[2]) + off:.0f}s", l)
            for l in text.splitlines() if re.match(r"# pace \d+-\d+s", l)]
    out = []
    for s in range(int(t_end)):
        parts = [f"view {mot[s]}"] if s in mot else []
        if s in new: parts.append("new: " + "; ".join(new[s]))
        out.append(f"{s + off:g}s: " + " | ".join(parts) if parts else f"{s + off:g}s: -")
    return pace, out

def build(chunks, budget):
    pace, lines = [], []
    for path, off in chunks:
        p, l = chunk_lines(open(path, encoding="utf-8").read(), off); pace += p; lines += l
    head = ["Text timeline of a video, one line per second (seconds from the start).",
            "'view' = which way the camera travels through the scene and how fast; 'new' = things seen for the first time that second.",
            "Pace lines give scroll speed per stretch."] + [p[2:] for p in pace]
    body = list(lines)
    while sum(len(x) + 1 for x in head + body) / 4 > budget:                  # over budget: trim the longest 'new' lists
        i = max(range(len(body)), key=lambda k: len(body[k]))
        if ";" not in body[i]: body[i] = body[i][:max(20, len(body[i]) - 20)]
        else: body[i] = body[i].rsplit(";", 1)[0]
    return "\n".join(head + body) + "\n"

if __name__ == "__main__":
    out, budget = sys.argv[1], int(sys.argv[2])
    chunks = [(a.rsplit(":", 1)[0], float(a.rsplit(":", 1)[1])) for a in sys.argv[3:]]
    txt = build(chunks, budget); open(out, "w", encoding="utf-8").write(txt); print(len(txt), "chars ~", len(txt) // 4, "tok")
