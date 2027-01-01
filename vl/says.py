"""VL layer `says`: what on-screen text says and WHEN it changes. No game rules, no coordinates, no new model: Windows' own text
reader (ocr.ps1). 1) read whole frames now and then; a word found in the same place twice = screen text. 2) re-read only those
places often. 3) write the changes, each with a time to look at.   python says.py VIDEO T0 T1"""
import sys, os, re, subprocess, tempfile, time, difflib, collections, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
WORKERS = 12
HERE = os.path.dirname(os.path.abspath(__file__))

def ocr(images, workers=WORKERS):
    """list of images -> list of [(x, y, w, h, word)]"""
    def part(ix):
        d = tempfile.mkdtemp(prefix='says_')
        for i in ix: cv2.imwrite(f'{d}/{i:05d}.png', images[i], [cv2.IMWRITE_PNG_COMPRESSION, 1])
        subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', f'{HERE}/ocr.ps1', d, d + '/o.tsv'], check=True, capture_output=True)
        return [l.rstrip('\n').split('\t') for l in open(d + '/o.tsv', encoding='utf-8-sig')]
    R = [[] for _ in images]; P = [list(range(k, len(images), workers)) for k in range(min(workers, len(images)))]
    with ThreadPoolExecutor(workers) as ex:
        for rows in ex.map(part, P):
            for f, x, y, w, h, s in rows: R[int(f)].append((int(x), int(y), int(w), int(h), s))
    return R

def grey(path, ts):
    def part(tt):
        c = cv2.VideoCapture(path); vf = c.get(5); o = []
        for t in tt:
            c.set(1, min(round(t * vf), int(c.get(7)) - 1)); ok, f = c.read(); o.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) if ok else None)
        return o
    with ThreadPoolExecutor(8) as ex: return [g for p in ex.map(part, [list(x) for x in np.array_split(ts, 8) if len(x)]) for g in p]

def places(R, sc, shape, need=2):
    """screen areas where words keep turning up in the same spot"""
    H, W = shape; n = np.zeros((H, W), np.int32)
    for r in R:
        m = np.zeros((H, W), np.uint8)
        for x, y, w, h, s in r:
            if re.search(r'\w', s): m[max(0, int(y / sc) - 2):int((y + h) / sc) + 3, max(0, int(x / sc) - 2):int((x + w) / sc) + 3] = 1
        n += m
    m = cv2.morphologyEx((n >= need).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 61), np.uint8)); k, _, st, _ = cv2.connectedComponentsWithStats(m)
    return [(max(0, x - 14), max(0, y - 5), min(W, x + w + 14), min(H, y + h + 5)) for x, y, w, h, a in st[1:] if h >= 8 and w >= 10]

def fix(s): return re.sub(r'\D', '', s.translate(str.maketrans('OoDQlI|SsBZ', '00001115582')))
def same(a, b): return a == b or difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio() > .6

def slots(reads):
    """reads: [(t, [(cx, cy, word)])] -> per fixed spot, its list of (t, word)"""
    C = []
    for t, ws in reads:
        for x, y, s in ws:
            c = min((c for c in C if abs(c['y'] - y) < 7 and abs(c['x'] - x) < 22), key=lambda c: abs(c['x'] - x), default=None)
            if c is None: c = dict(x=x, y=y, v=[]); C.append(c)
            c['v'].append((t, s))
    return C

def changes(v, dt):
    """keep a value only if read twice in a row (one odd read = reader's mistake); -> [(time first seen, value)]"""
    num = np.mean([bool(fix(s)) and sum(ch.isdigit() for ch in s) * 2 >= len(re.sub(r'\W', '', s)) for _, s in v]) > .5
    v = [(t, fix(s) if num else s) for t, s in v]; v = [(t, s) for t, s in v if s]; o = []; eq = (lambda a, b: a == b) if num else same
    for (t, s), (t2, s2) in zip(v, v[1:]):
        if eq(s, s2) and t2 - t < 4 * dt and not (o and eq(o[-1][1], s)): o.append((t, s))
    # the old value was last read long before the new one: the change happened somewhere in between, so say the range
    R = {}
    for i in range(1, len(o)):
        last = max((t for t, s in v if t < o[i][0] and eq(s, o[i - 1][1])), default=o[i][0])
        if o[i][0] - last > 3.5 * dt: R[o[i][0]] = last
    return num, o, R

def phrases(reads, skip, dt):
    """words on one row = one phrase; listed when it first shows something new (twice in a row, 4+ letters)"""
    rows = []; out = []
    for t, ws in reads:
        g = []
        for x, y, w in sorted(ws, key=lambda q: q[0]):
            if any(abs(c['x'] - x) < 22 and abs(c['y'] - y) < 7 for c in skip): continue
            r = next((r for r in g if abs(r[0] - y) < 6), None)
            if r: r[2].append(w)
            else: g.append([y, x, [w]])
        for y, x, ws_ in g:
            p = ' '.join(ws_); row = next((r for r in rows if abs(r['y'] - y) < 7 and abs(r['x'] - x) < 80), None)
            if len(re.sub(r'[^A-Za-z]', '', p)) < 4: continue
            if row is None: row = dict(x=x, y=y, last=None, seen=[]); rows.append(row)
            if row['last'] and same(row['last'][1], p) and t - row['last'][0] < 4 * dt and not any(same(p, q) for q in row['seen']): out.append((row['last'][0], x, y, p))
            if row['last'] and same(row['last'][1], p): row['seen'] = row['seen'][-30:] + [p]
            row['last'] = (t, p)
    return sorted(out)

def trusted(v, o):
    """share of raw reads that agree with the value reported at that moment; a number the reader keeps misreading is dropped, not shown"""
    ok = 0
    for t, s in v: cur = [x for u, x in o if u <= t]; ok += bool(cur) and fix(s) == cur[-1]
    back = sum(o[i][1] == o[i + 2][1] for i in range(len(o) - 2))        # 20 -> 0 -> 20: flapping, a misread
    return ok / len(v) >= .7 and back <= len(o) / 4

def line(num, o, R={}):
    at = lambda t: f'between {R[t]:.1f} and {t:.1f}' if t in R else f'{t:.1f}'
    if not num: return ' -> '.join(f'"{s}" {t:.1f}' for t, s in o)
    out = []; i = 0
    while i < len(o):                                                    # a steady count becomes one item
        j = i
        while j + 1 < len(o) and abs(int(o[j + 1][1]) - int(o[j][1])) == 1 and (j == i or int(o[j + 1][1]) - int(o[j][1]) == int(o[i + 1][1]) - int(o[i][1])): j += 1
        if j - i >= 2: out.append(f'{o[i][1]} {o[i][0]:.1f} ..{"up" if int(o[j][1]) > int(o[i][1]) else "down"} by 1s.. {o[j][1]} {o[j][0]:.1f}'); i = j + 1
        else: out.append(f'{o[i][1]} {at(o[i][0])}'); i += 1
    return ' -> '.join(out)

def says(path, t0, t1, scan=1.0, dt=.2, sc=3):
    w0 = time.time(); ts = np.arange(t0, t1, scan); G = grey(path, ts); big = lambda g: cv2.resize(g, None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
    P = places(ocr([big(g) for g in G]), sc, G[0].shape); w1 = time.time()
    if not P: return 'text unreadable', P, (w1 - w0, 0)
    td = np.arange(t0, t1, dt); D = grey(path, td); jobs = []; sheets = []
    for x0, y0, x1, y1 in P:                                             # many moments of one spot on one sheet: one read does them all
        h = (y1 - y0) * sc + 12; per = max(1, 2400 // h)
        for s in range(0, len(td), per):
            part = list(range(s, min(s + per, len(td)))); im = np.full((h * len(part), (x1 - x0) * sc), 0, np.uint8)
            for k, i in enumerate(part):
                if D[i] is not None: im[k * h:k * h + h - 12] = big(D[i][y0:y1, x0:x1])          # past the end of the video: leave blank
            sheets.append(im); jobs.append((x0, y0, h, part))
    reads = collections.defaultdict(list)
    for (x0, y0, h, s), r in zip(jobs, ocr(sheets)):
        for x, y, w, hh, word in r:
            k = (y + hh // 2) // h
            if k < len(s): reads[s[k]].append((x0 + (x + w / 2) / sc, y0 + (y + hh / 2 - k * h) / sc, word))
    rd = [(td[k], reads[k]) for k in sorted(reads) if k < len(td)]; L = []; N = []; bad = 0
    for c in sorted(slots(rd), key=lambda c: (round(c['y'] / 12), c['x'])):
        if len(c['v']) < 3: continue
        num, o, R = changes(c['v'], dt)
        if num:
            N.append(c)
            if len(o) > 1 and not trusted(c['v'], o): bad += 1
            elif len(o) > 1: L.append(f"({c['x']:.0f},{c['y']:.0f}) " + line(num, o, R))
    T = phrases(rd, N, dt)
    x = 'numbers on screen (place: value time -> ...):\n' + ('\n'.join(L) or 'no change could be read (small or fast numbers are often missed)') + (f'\n({bad} more changed but could not be read reliably: look at the frames)' if bad else '') + '\ntext appearing (time place "as read", spelling is rough):\n' + ('\n'.join(f'{t:.1f} ({x:.0f},{y:.0f}) "{p[:90]}"' for t, x, y, p in T) or 'none read')
    return x, P, (w1 - w0, time.time() - w1)

if __name__ == '__main__':
    x, P, w = says(sys.argv[1], float(sys.argv[2]), float(sys.argv[3])); print(f'{len(P)} text areas; find {w[0]:.1f}s + re-read {w[1]:.1f}s; ~{len(x) // 3} tokens'); print(x.encode('ascii', 'replace').decode())
