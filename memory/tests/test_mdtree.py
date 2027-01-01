import os, sys, shutil, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mdtree

def fresh():
    d = tempfile.mkdtemp(); src = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for x in ("index.md", "lessons", "video", "genre"):
        (shutil.copytree if os.path.isdir(os.path.join(src, x)) else shutil.copy)(os.path.join(src, x), os.path.join(d, x))
    return mdtree.Memory(d)

m = fresh(); ok = 0; R = mdtree._rows
# 1 root = lessons / video / genre; only video/<id> has short-term + long-term
assert [r["name"] for r in R(m.root)][:3] == ["lessons/", "video/", "genre/"]; ok += 1
v = m.video("clip-a", "test clip")
assert [r["name"] for r in R(v.dir)] == ["short-term/", "long-term/"]
assert not any("term" in r["name"] for f in ("lessons", "genre", "genre/gd") for r in R(os.path.join(m.root, f))); ok += 1
# 3 gate: low score stays short-term; approved / high score -> this video's long-term
v.remember("box a at (0, 0) size 10x10", "bad thing", score=0.2)
v.remember("box b at (5, 5) size 20x20 fill #FF0000", "red square on plain ground", score=0.9)
v.remember("circle c at (1, 1) size 4x4", "dot", approved=True)
p, merged, kept = v.consolidate()
assert sorted(p) == ["dot.vl", "red-square-on-plain-ground.vl"] and kept == ["bad-thing.vl"], (p, kept); ok += 1
# 4 near-duplicate merges, better score kept
v.remember("box b at (5, 5) size 20x20 fill #FF0000", "red square again", score=0.95)
p, merged, kept = v.consolidate()
assert p == [] and merged == ["red-square-again.vl"]
assert "0.95" in open(os.path.join(v.lt, "examples", "red-square-on-plain-ground.vl")).read(); ok += 1
# 5 recall from the ROOT reaches a video's example (keywords propagated up); unrelated words find nothing
hits = [os.path.basename(h[0]) for h in m.recall("red square")]
assert hits and hits[0] == "red-square-on-plain-ground.vl", hits
assert m.recall("zebra xylophone") == []; ok += 1
# 6 videos don't leak: a second video's recall under its folder doesn't see clip-a's example
w = m.video("clip-b", "other clip")
assert m.recall("red square", under=os.path.relpath(w.dir, m.root)) == []; ok += 1
# 7 short-term forgets (cap) and clearing it never touches long-term
for i in range(mdtree.EVENT_CAP + 50): v.note_event(i * 0.1, f"e{i}")
ev = open(os.path.join(v.st, "events.md")).read().splitlines()
assert len(ev) == mdtree.EVENT_CAP + 1 and ev[-1].endswith(f"e{mdtree.EVENT_CAP + 49}")
n = len(R(os.path.join(v.lt, "examples"))); v.clear_short_term()
assert not os.path.exists(v.st) and len(R(os.path.join(v.lt, "examples"))) == n; ok += 1
# 8 generalise: only trusted examples move up to genre; untrusted refused
m.generalise(v, "dot.vl", "toys")
assert os.path.exists(os.path.join(m.root, "genre", "toys", "examples", "dot.vl"))
try: m.generalise(v, "bad-thing.vl", "toys"); raise SystemExit("untrusted example was generalised")
except FileNotFoundError: pass
ok += 1
# 9 seeded content survived the move: gd example reachable from root, lesson findable
assert any("side-scrolling" in os.path.basename(h[0]) for h in m.recall("corridor scroll gd example")), m.recall("corridor scroll gd example")
assert any(h[0].endswith("learned.md") for h in m.recall("lesson overlay hud")); ok += 1
# 10 a session keeps its videos out of video/ and has its own short-term for what the viewer saw
n_vid = len(R(os.path.join(m.root, "video"))); S = m.session("live test", "test")
x = S.video("some short"); x.note_event(1.0, "flash")
assert len(R(os.path.join(m.root, "video"))) == n_vid and os.path.isdir(S.st) and x.dir.startswith(S.root); ok += 1
print(f"{ok}/10 pass")
