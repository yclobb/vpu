"""Text changes -> txt[time, how long, 'text'] lines.
Hits from txtchange (usually-still pixels that jump), minus cut moments, grouped into events; each event is read
by RapidOCR on the whole frame before and after (whole frames read stylised digits better than tight crops),
keeping only text inside the changed area. A line is written only when the text there actually changed."""
import sys, os, cv2, numpy as np
from looks import clips
from txtchange import changes, GW, GH
from rapidocr_onnxruntime import RapidOCR
ocr = RapidOCR()

def events(T, hit, whole):
    cutf = whole > .35; cutf = cutf | np.roll(cutf, 1) | np.roll(cutf, -1)    # a cut changes most of the screen: skip it and its neighbours
    busy = hit.mean(0) > .2; ev = []
    for i in range(len(T)):
        h = hit[i] & ~busy
        if cutf[i] or not h.any(): continue
        if ev and T[i] - ev[-1][1] <= .41 and (h & ev[-1][2]).any(): ev[-1][1] = T[i]; ev[-1][2] |= h
        else: ev.append([T[i], T[i], h.copy()])
    return ev

def read(cap, t, box):
    cap.set(0, max(0, t)*1000); ok, f = cap.read()
    if not ok: return ''
    H, W = f.shape[:2]; x0, x1, y0, y1 = box; r, _ = ocr(f)
    got = [((round(np.mean([p[1] for p in b[0]])/(.04*H)), b[0][0][0]), b[1]) for b, in [(x,) for x in (r or [])] if b[2] >= .5 and x0 <= np.mean([p[0] for p in b[0]])/W <= x1 and y0 <= np.mean([p[1] for p in b[0]])/H <= y1]
    return [w for _, w in sorted(got)]                # one entry per OCR box, row then left to right

import re
from collections import Counter
PH = '\x00'                                         # marks a whole phrase (a caption line): compared and printed as one unit
def norm(boxes):                                   # OCR jitter: 'B1/3'/'81/3' -> '1/3'; '5ch' -> '5'; keeps decimals (14.31)
    out = []
    for box in boxes:
        if len(box.split()) >= 3 and sum(c.isalpha() for c in box) >= 8: out.append(PH + box.strip()); continue
        for w in box.split():
            f = re.search(r'(\d)/(\d+)', w); m = re.match(r'\d+(?:[.:]\d+)?', w)
            w = f'{f[1]}/{f[2]}' if f else m[0] if m else re.sub(r'[^A-Za-z]', '', w).upper()
            if (w[:1].isdigit() or len(w) >= 4) and w not in out: out.append(w)
    return out

def near(a, b):                                    # a misspelling of something already there (OCR jitter on a logo or caption)
    import difflib
    if a[0] == PH or b[0] == PH: return a[0] == b[0] and difflib.SequenceMatcher(None, a.upper(), b.upper()).ratio() >= .8
    if abs(len(a)-len(b)) > 2: return False
    return difflib.SequenceMatcher(None, a, b).ratio() >= .6

def notes(path, end=None):
    T, hit, _, whole = changes(path, cut=True); cap = cv2.VideoCapture(path); end = end or T[-1]; rows = []
    ev = events(T, hit, whole)
    for j, (a, b, h) in enumerate(ev):
        ys, xs = np.nonzero(h)
        box = ((xs.min()-1)/GW, (xs.max()+2)/GW, (ys.min()-1)/GH*464/470, (ys.max()+2)/GH*464/470)
        reads = [norm(read(cap, t, box)) for t in (b+.2, b+.4, b+.6)]; order = [w for r in reads for w in r]                 # one read is flaky in motion ('5ch','','6ch','')
        before = set(norm(read(cap, a-.25, box))) | set(norm(read(cap, a-.45, box)))
        after = {w for w in order if w[0].isdigit() or (w[0] == PH and sum(any(near(w, v) for v in r) for r in reads) >= 2) or sum(w in r for r in reads) >= 2}   # numbers: any read; words: 2 of 3
        rows.append((a, b, box, before, after, list(dict.fromkeys(order))))
    seen = Counter(w for r in rows for w in r[3] | r[4] if not w[0].isdigit())   # words in many events = watermark/logo
    out = []
    for a, b, box, before, after, order in rows:
        new = {w for w in after - before if w[0].isdigit() or (seen[w] <= 2 and not any(near(w, v) for v in before) and not any(w != v and near(w, v) for v in after if v in before))}
        if new and out and a - out[-1][0] < 1.5 and ' '.join(' '.join([w.lstrip(PH) for w in order if w in new]).split()[:12])[:80] == out[-1][2]: continue   # same change seen by the next event
        if not new: continue
        d = end - a                                  # how long it stays: read forward until it's gone twice in a row
        for x in (.3, .6, 1, 2, 4, 8, 16, 32, 64):
            if b + x > end: break
            if not (new & set(norm(read(cap, b+x, box)))) and not (new & set(norm(read(cap, b+x+.2, box)))): d = b + x - a; break
        items = []
        for w in order:                              # drop near-duplicate phrases inside one line ('How to Use.the' / 'How to Usethe')
            if w in new and not any(near(w, v) for v in items): items.append(w)
        out.append((round(a, 1), round(d, 1), items, ' '.join(w.lstrip(PH) for w in sorted(before - after))[:60]))
    return len(ev), out

def text(items): return ' '.join(' '.join(w.lstrip(PH) for w in items).split()[:12])[:80]

def tidy(out, cap_lines=12, cap_chars=600):
    lines = []
    for t, d, items, was in out:
        dec = [w for w in items if re.fullmatch(r'\d+[.:]\d+', w)]
        if dec and len(dec) == len(items) and lines and lines[-1][3] == 'timer' and t - (lines[-1][0] + lines[-1][1]) < 4:
            T0, _, v0, _ = lines[-1]; lines[-1] = (T0, round(t + d - T0, 1), f'{v0.split(">")[0]}>{dec[-1]}', 'timer'); continue
        if dec and len(dec) == len(items): lines.append((t, d, f'timer {dec[0]}>{dec[-1]}', 'timer')); continue
        if lines and t - lines[-1][0] < 1.5 and text(items) == lines[-1][2]: continue    # the same change seen by the next event
        lines.append((t, d, text(items), ''))
    keep = sorted(range(len(lines)), key=lambda i: len(lines[i][2]))     # short lines first (badges, counters, captions) under a budget
    ch, sel = 0, set()
    for i in keep:
        if len(sel) < cap_lines and ch + len(lines[i][2]) <= cap_chars: sel.add(i); ch += len(lines[i][2])
    return [(t, d, s.replace('timer ', 'timer ').replace('>', '→')) for i, (t, d, s, _) in enumerate(lines) if i in sel]

if __name__ == '__main__':
    import json, os
    os.makedirs('txtcache', exist_ok=True)
    ks = sys.argv[1:] or sorted(clips())
    for k in ks:
        f = f'txtcache/{k}.json'
        if os.path.exists(f): n, out = json.load(open(f, encoding='utf8'))
        else: n, out = notes(clips()[k]); json.dump([n, out], open(f, 'w', encoding='utf8'))
        lines = tidy(out)
        print(f'{k}: events {n}, raw {len(out)}, kept {len(lines)}, ~{sum(len(x[2]) + 12 for x in lines)//4} tok', flush=True)
        for t, d, s in lines: print(f"   txt[{t}, {d}, '{s}']", flush=True)

def for_pack(k):
    """kept txt lines for clip k (from txtcache) + the changed box of each, for close-up bursts"""
    import json
    n, out = json.load(open(f'{os.path.dirname(os.path.abspath(__file__))}/txtcache/{k}.json', encoding='utf8'))
    lines = tidy(out); T, hit, _, whole = changes(clips()[k], cut=True); boxes = {}
    for a, b, h in events(T, hit, whole):
        ys, xs = np.nonzero(h); boxes[round(float(a), 1)] = (max(0, (xs.min()-1)/GW), min(1, (xs.max()+2)/GW), max(0, (ys.min()-1)/GH), min(1, (ys.max()+2)/GH))
    return [(t, d, s, boxes.get(t)) for t, d, s in lines]
