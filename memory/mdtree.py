"""VPU memory as an MD tree (design doc "Memory: MDTree"). Layout (Lucas 2026-12-10):

memory/
  index.md            root: lessons/ | video/ | genre/
  lessons/            general knowledge for ANY video: spec, motion, rules, label/behaviour vocabulary, learned.md
  video/<id>/         context for ONE video; the only folder with a time split:
    short-term/         now: events.md (capped, forgets), candidates/ (VL not yet trusted), patches/
    long-term/          what this video is like: facts.md, examples/ (passed the quality gate)
  genre/<name>/       context for a series/genre (gd/ = Geometry Dash): rules, examples, names

Every folder has index.md rows "name | go here when | keywords"; recall() walks index rows only (one index at a
time, like MDTree), and a filed leaf's keywords propagate up to its ancestors' rows so the walk can reach it.
Live per-frame lookups do NOT come here (doc: MDTree is the durable store, the in-memory index is the live path)."""
from __future__ import annotations
import os, re, shutil, time

ROOT = os.path.dirname(os.path.abspath(__file__))
HEAD = "name | go here when | keywords"
EVENT_CAP = 200          # short-term forgets: only the newest events stay
GATE = 0.6               # quality gate (doc: "filed only if the visual critic scores it above a threshold, or the user approves it")
DUP = 0.9                # near-duplicate = token Jaccard above this -> merge, don't add


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "item"


def _words(s):
    return set(re.findall(r"[a-z0-9]+", s.lower()))


def _rows(folder):
    p = os.path.join(folder, "index.md")
    if not os.path.exists(p): return []
    out = []
    for ln in open(p, encoding="utf-8").read().splitlines():
        parts = [x.strip() for x in ln.split("|")]
        if len(parts) == 3 and parts[0] != "name" and not ln.startswith("#"):
            out.append(dict(name=parts[0], when=parts[1], keys=parts[2]))
    return out


def _add_row(folder, name, when, keys, title=None):
    os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, "index.md")
    if not os.path.exists(p):
        open(p, "w", encoding="utf-8").write(f"# {title or os.path.basename(folder)}\n{HEAD}\n")
    rows = _rows(folder); new = dict(name=name, when=when, keys=keys)
    i = next((k for k, r in enumerate(rows) if r["name"] == name), None)
    if i is None: rows.append(new)
    else: rows[i] = new                                  # update in place: row order is part of the index
    head = [l for l in open(p, encoding="utf-8").read().splitlines() if l.startswith("#") or l == HEAD]    # never assume two header lines: a file without them had its first rows copied on every save
    open(p, "w", encoding="utf-8").write("\n".join(head + [f"{r['name']} | {r['when']} | {r['keys']}" for r in rows]) + "\n")


def _body(txt):
    """VL lines only (the # meta header is not content, so it must not affect duplicate detection)."""
    return chr(10).join(l for l in txt.splitlines() if not l.startswith("# "))


KEY_CAP = 40             # a branch row lists at most this many keywords of what is below it


def _propagate(folder, keys):
    """Add keywords of a newly filed leaf to every ancestor's index row, so the walk can find it from the root."""
    stop = {"the", "and", "with", "through", "from", "into", "for", "that", "this", "over", "under"}
    new = [w for w in re.split(r"[,\s]+", keys.lower()) if len(w) > 2 and w not in stop]
    child = folder
    while True:
        parent = os.path.dirname(child)
        rows = _rows(parent)
        name = os.path.basename(child) + "/"
        row = next((r for r in rows if r["name"] == name), None)
        if row is None: return
        have = [k.strip() for k in row["keys"].split(",") if k.strip()]
        for w in new:
            if w not in have and len(have) < KEY_CAP: have.append(w)
        _add_row(parent, name, row["when"], ", ".join(have))
        child = parent


def _jaccard(a, b):
    a, b = _words(a), _words(b)
    return len(a & b) / max(len(a | b), 1)




class Video:
    """One video's context: short-term (now) and long-term (what this video is like)."""
    def __init__(self, mem, vid, about=""):
        self.mem, self.vid = mem, vid
        self.dir = os.path.join(mem.root, "video", _slug(vid))
        self.st, self.lt = os.path.join(self.dir, "short-term"), os.path.join(self.dir, "long-term")
        if not os.path.exists(os.path.join(self.dir, "index.md")):
            _add_row(os.path.join(mem.root, "video"), _slug(vid) + "/", f"context for video {vid}: {about}", about or vid)
            _add_row(self.dir, "short-term/", "now: recent events, VL candidates not yet trusted, patches just seen",
                     "now, recent, events, candidate, patch", f"video {vid}")
            _add_row(self.dir, "long-term/", "what this video is like: facts and trusted VL", "facts, subject, palette, hud, example")

    # short term
    def note_event(self, t, text):
        """Append an event; keep only the newest EVENT_CAP (short-term forgets)."""
        os.makedirs(self.st, exist_ok=True); p = os.path.join(self.st, "events.md")
        lines = open(p, encoding="utf-8").read().splitlines() if os.path.exists(p) else ["# recent events (newest last)"]
        lines.append(f"- {t:.2f}s {text}")
        lines = lines[:1] + lines[1:][-EVENT_CAP:]
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        _add_row(self.st, "events.md", "what just happened in this video (capped, oldest drop off)", "event, recent, now")

    def remember(self, vl_text, pattern, tags="", score=None, approved=False):
        """File VL as a short-term CANDIDATE (doc: passing checks makes a candidate, not an example)."""
        d = os.path.join(self.st, "candidates"); os.makedirs(d, exist_ok=True)
        name = _slug(pattern) + ".vl"
        meta = f"# pattern: {pattern}\n# tags: {tags}\n# score: {score}\n# approved: {approved}\n"
        open(os.path.join(d, name), "w", encoding="utf-8").write(meta + vl_text.strip() + "\n")
        _add_row(d, name, f"candidate: {pattern} (score {score}, approved {approved})", f"{pattern}, {tags}", "candidates (not yet trusted)")
        if not any(r["name"] == "candidates/" for r in _rows(self.st)):
            _add_row(self.st, "candidates/", "VL that passed checks but not the quality gate yet", "candidate, vl, pending")
        return name

    def clear_short_term(self):
        shutil.rmtree(self.st, ignore_errors=True)
        rows = [r for r in _rows(self.dir)]          # keep the short-term/ row: the folder comes back when used

    # long term
    def fact(self, text, keys=""):
        """A durable fact about this video (its subject, palette, overlay place...)."""
        os.makedirs(self.lt, exist_ok=True); p = os.path.join(self.lt, "facts.md")
        old = open(p, encoding="utf-8").read() if os.path.exists(p) else f"# facts about video {self.vid}\n"
        if text not in old: open(p, "w", encoding="utf-8").write(old + f"- {text}\n")
        _add_row(self.lt, "facts.md", "what this video is like", keys or "facts")
        _propagate(self.lt, keys or text)

    def consolidate(self, gate=GATE):
        """Short -> long through the doc's quality gate (score >= gate or approved); near-duplicates merge.
        Returns (promoted, merged, kept)."""
        return _promote(os.path.join(self.st, "candidates"), os.path.join(self.lt, "examples"), gate)


class Memory:
    def __init__(self, root=ROOT):
        self.root = root

    def video(self, vid, about=""):
        return Video(self, vid, about)

    def session(self, name, about=""):
        """A live-watching session (private, not in git): its own short-term (what the VIEWER has seen, which belongs to
        no single video) and video/ for each thing watched in it, so scrolling 40 Shorts makes 40 folders HERE, not in video/."""
        d = os.path.join(self.root, "session", _slug(name))
        _add_row(self.root, "session/", "live watching sessions: what was seen and when (private, not in git)", "session, live, watching, seen, now")
        if not os.path.exists(os.path.join(d, "index.md")):
            _add_row(os.path.join(self.root, "session"), _slug(name) + "/", f"live session {name}: {about}", about or name, "sessions")
            _add_row(d, "short-term/", "what the viewer has seen (seen.txt) and recent events across videos", "seen, now, recent", f"session {name}")
            _add_row(d, "video/", "each video or window watched in this session", "video, watched")
        m = Memory(d); m.st = os.path.join(d, "short-term"); os.makedirs(m.st, exist_ok=True)
        return m

    def genre_dir(self, name):
        d = os.path.join(self.root, "genre", _slug(name))
        if not os.path.exists(os.path.join(d, "index.md")):
            _add_row(os.path.join(self.root, "genre"), _slug(name) + "/", f"context for genre {name}", name)
            _add_row(d, "examples/", f"example VL of {name} footage, by spatial pattern", "example, pattern", f"genre {name}")
        return d

    def generalise(self, video, example_name, genre):
        """Copy a trusted example of one video into its genre (only long-term examples can move up)."""
        src = os.path.join(video.lt, "examples", example_name)
        if not os.path.exists(src): raise FileNotFoundError("only a long-term (trusted) example can be generalised")
        d = os.path.join(self.genre_dir(genre), "examples"); os.makedirs(d, exist_ok=True)
        txt = open(src, encoding="utf-8").read(); meta = dict(re.findall(r"^# (\w+): (.*)$", txt, re.M))
        shutil.copy(src, os.path.join(d, example_name))
        keys = f"{meta.get('pattern', '')}, {meta.get('tags', '')}"
        _add_row(d, example_name, f"VL for: {meta.get('pattern', '')} (from video {video.vid})", keys, "examples")
        _propagate(d, keys)

    def add_lesson(self, text, keys=""):
        p = os.path.join(self.root, "lessons", "learned.md")
        old = open(p, encoding="utf-8").read()
        if text not in old: open(p, "w", encoding="utf-8").write(old.rstrip("\n") + f"\n- {text}\n")
        if keys: _propagate(os.path.join(self.root, "lessons"), keys)

    def recall(self, words, k=3, under=None):
        """Best-matching leaves for `words`, walking index rows from the root (or a subfolder)."""
        q = _words(words); hits = []
        def walk(folder, up):
            # Every branch is entered: a parent row's keywords are capped (KEY_CAP), so a leaf filed after the cap is NOT
            # listed above it; gating the descent on the parent row made such leaves unreachable (recall got worse as memory grew).
            # The leaf's own row decides; parent matches only break ties.
            for r in _rows(folder):
                s = len(q & _words(r["when"] + " " + r["keys"]))
                path = os.path.join(folder, r["name"].rstrip("/"))
                if os.path.isdir(path):
                    walk(path, up + s)
                elif s and os.path.exists(path):
                    hits.append((s + 0.01 * up, path))
        walk(os.path.join(self.root, under) if under else self.root, 0)
        hits.sort(key=lambda h: -h[0])
        return [(p, open(p, encoding="utf-8").read()) for _, p in hits[:k]]


def _promote(d, ex, gate):
    done = ([], [], [])
    for r in list(_rows(d)):
        p = os.path.join(d, r["name"]); txt = open(p, encoding="utf-8").read()
        meta = dict(re.findall(r"^# (\w+): (.*)$", txt, re.M))
        score = float(meta["score"]) if meta.get("score") not in (None, "None") else None
        if not (meta.get("approved") == "True" or (score is not None and score >= gate)):
            done[2].append(r["name"]); continue
        body = _body(txt); os.makedirs(ex, exist_ok=True)
        dup = next((e for e in _rows(ex) if _jaccard(body, _body(open(os.path.join(ex, e["name"]), encoding="utf-8").read())) > DUP), None)
        if dup:
            old = dict(re.findall(r"^# (\w+): (.*)$", open(os.path.join(ex, dup["name"]), encoding="utf-8").read(), re.M)).get("score")
            if score is not None and (old in (None, "None") or score > float(old)):
                open(os.path.join(ex, dup["name"]), "w", encoding="utf-8").write(txt)    # keep the better copy
            done[1].append(r["name"])
        else:
            shutil.copy(p, os.path.join(ex, r["name"]))
            keys = f"{meta.get('pattern', '')}, {meta.get('tags', '')}"
            _add_row(ex, r["name"], f"VL for: {meta.get('pattern', '')}", keys, "examples (by spatial pattern)")
            parent = os.path.dirname(ex)
            if not any(x["name"] == "examples/" for x in _rows(parent)):
                _add_row(parent, "examples/", "trusted VL of this video (passed the quality gate)", "example, trusted, vl")
            _propagate(ex, keys)
            done[0].append(r["name"])
        os.remove(p)
        rest = [x for x in _rows(d) if x["name"] != r["name"]]
        open(os.path.join(d, "index.md"), "w", encoding="utf-8").write(
            "# candidates (not yet trusted)\n" + HEAD + "\n" + "".join(f"{x['name']} | {x['when']} | {x['keys']}\n" for x in rest))
    return done
