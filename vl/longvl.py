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
            "Pace lines give scroll speed per stretch."]
    merged = []                                                                # neighbouring stretches with the same word -> one
    for p in pace:
        m = re.match(r"# pace (\d+)-(\d+)s: ([a-z ]+)", p)
        pm = re.match(r"pace (\d+)-(\d+)s: ([a-z ]+)", merged[-1]) if merged else None
        if m and pm and pm[3].strip() == m[3].strip(): merged[-1] = f"pace {pm[1]}-{m[2]}s: {m[3].strip()}"
        else: merged.append(p[2:])
    while merged and sum(len(x) + 1 for x in merged) / 4 > budget / 4: merged.pop()   # pace gets at most a quarter of the budget
    head += merged
    # merge runs of seconds with the same view and nothing new into one range line (long videos: most seconds are quiet)
    body = []
    for l in lines:
        m = re.match(r"([\d.]+)s: (view [^|]*?|-)\s*$", l)
        pm = re.match(r"([\d.]+)(?:-([\d.]+))?s: (view [^|]*?|-)\s*$", body[-1]) if body else None
        if m and pm and pm[3] == m[2]:
            body[-1] = f"{pm[1]}-{m[1]}s: {m[2]}"
        else: body.append(l)
    body = [l for l in body if not l.endswith(": -")]
    quiet = [k for k, l in enumerate(body) if "new:" not in l]                  # drop content-free lines first, latest first
    while quiet and sum(len(x) + 1 for x in head + body) / 4 > budget: body.pop(quiet.pop())
    for _ in range(20000):
        if not body: break                                                    # over budget: trim the longest lines (bounded)
        if sum(len(x) + 1 for x in head + body) / 4 <= budget: break
        i = max(range(len(body)), key=lambda k: len(body[k]))
        if ";" in body[i]: body[i] = body[i].rsplit(";", 1)[0]
        elif len(body[i]) > 40: body[i] = body[i][:len(body[i]) - 15]
        else: body.pop(i)                                                     # nothing left to shorten: drop the line
    return "\n".join(head + body) + "\n"

if __name__ == "__main__":
    out, budget = sys.argv[1], int(sys.argv[2])
    chunks = [(a.rsplit(":", 1)[0], float(a.rsplit(":", 1)[1])) for a in sys.argv[3:]]
    txt = build(chunks, budget); open(out, "w", encoding="utf-8").write(txt); print(len(txt), "chars ~", len(txt) // 4, "tok")
