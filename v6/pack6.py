"""VPU6 pack: many small pictures (WHEN) + a few full-size close-ups (WHERE) + short event notes, in one token budget.

  python pack6.py all            every test22/test23 clip -> packs/<clip>/{sheetN.png, closeups.png, notes.txt}
when   'cover': the next picture is the moment that shows most of what no chosen picture shows yet
where  surprise x lost detail, against the rest of that frame (a speckled pan is lost detail everywhere, so it cancels);
       touching cells join, so a line of text is one close-up
"""
import math, os, re, sys, glob
import cv2, numpy as np
from when import HERE, RATE, see, pack, clips, distances, cover, even
from looks import GX, GY, CW, CH, W, H, STEP
TW, TH, COLS, ROWS = 160, 90, 7, 7
CLOSE_TOKENS, CLOSE_N = 420, 14
SOUND_PICKS = os.environ.get('SOUND_PICKS', '1') == '1'
LINKS = os.environ.get('LINKS', '1') == '1'
GROW = os.environ.get('GROW', '1') == '1'
SKIP_SHOWN = os.environ.get('SKIP_SHOWN', '0') == '1'
LEVELS = os.environ.get('LEVELS', '1') == '1'        # audit fix 1: dips/steps against the clip's own level
SHOT_STARTS = os.environ.get('SHOT_STARTS', '1') == '1'  # audit fix 2+3: a picture 0.2 s into every shot + the first moment
BIG = float(os.environ.get('BIG', '0'))      # OFF: test27 BIG 0.4 + HALO 0.25 = 119 vs 124 (COUNT 18.5 -> 12, fewer small tiles)      # share of picture tokens for 320x180 pictures where shrinking loses most detail (0 = off)
TXT = os.environ.get('TXT', '0') == '1'      # add TEXT ON SCREEN lines (txtnotes: OCR of changes in usually-still places)
BURST = os.environ.get('BURST', '0') == '1'  # each kept text change also gets a full-size close-up first, inside the same close-up budget
CAM = os.environ.get('CAM', '0') == '1'      # add CAMERA lines (camcache/, camera.py: zoom with box, pan, tilt)
SPEECH = os.environ.get('SPEECH', '0') == '1'  # add SPEECH lines (speechcache/, faster-whisper base)
HALO = float(os.environ.get('HALO', '0'))   # close-ups widen by this share of their size on each side, so labels come along
BW, BH, BCOLS = 320, 180, 3
def big_moments(name, m):
    d = np.load(f'{HERE}/tables/{name}.npz'); T, lost = d['T'], d['lost'].mean(1); gap = 40. / max(m, 1); out = []
    for i in np.argsort(-lost):
        if len(out) >= m: break
        if all(abs(T[i] - t) >= gap for t in out): out.append(float(T[i]))
    return sorted(out)
def big_tok(m): return sum(tok(min(BCOLS, m - k)*BW, math.ceil(min(12, m - k)/BCOLS)*BH) for k in range(0, m, 12))

def tok(w, h): return math.ceil(w/28)*math.ceil(h/28)
def sheets(n):
    return sum(tok(min(COLS, k)*TW, math.ceil(k/COLS)*TH) for k in [min(COLS*ROWS, n-i) for i in range(0, n, COLS*ROWS)])

def notes(name):
    """the same event and sound lines VPU5 gave its readers, so only the pictures differ"""
    t, c = name.split('-')
    text = open(f'{HERE}/../footage/test22/packs/VPU5/c{c}/vpu.txt', encoding='utf-8').read() if t == '22' else pack.notes(f'{HERE}/../footage/test23/c{c}')
    return text[text.index('PICTURE EVENTS'):] if 'PICTURE EVENTS' in text else text

def closeups(name):
    d = np.load(f'{HERE}/tables/{name}.npz'); T, r, lost = d['T'], d['reward'], d['lost']
    if os.environ.get('REWARD', 'hint') == 'hint': r = d['hint'] * lost      # new in the blurry view x detail the small picture loses
    v = r * np.clip(1 - np.median(lost, 1, keepdims=True)/np.maximum(lost, 1e-6), 0, 1); v = v.reshape(-1, GY, GX); out = []
    while len(out) < 60:
        t, y, x = np.unravel_index(v.argmax(), v.shape); top = v[t, y, x]
        if top < .01: break
        L = lost[t].reshape(GY, GX); grow = (v[t] >= top*.25) | (GROW and (L >= .5*L[y, x]))   # detail that continues (a line of text) joins
        n, lab = cv2.connectedComponents(grow.astype(np.uint8), connectivity=4); ys, xs = np.nonzero(lab == lab[y, x])
        x0 = max(xs.min(), x-3); x1 = min(xs.max(), x+3); y0 = max(ys.min(), y-1); y1 = min(ys.max(), y+1)
        out.append((float(T[t]), x0*CW, y0*CH, (x1-x0+1)*CW, (y1-y0+1)*CH, float(top)))
        v[max(0, t-3):t+4, y0:y1+1, x0:x1+1] = 0             # 1.5 s either side: same thing
        v[:, y0:y1+1, x0:x1+1] *= .6                          # a place looked at often is worth less each time
    return out

def build(name, budget=3000):
    path = clips()[name]; out = f"{HERE}/{os.environ.get('PACKDIR', 'packs')}/{name}"; os.makedirs(out, exist_ok=True); [os.remove(f) for f in glob.glob(out+'/*')]
    body = notes(name)
    if LEVELS: import levels; body += '\n' + levels.notes(path)
    def cache(k): p = f'{HERE}/{k}cache/{name}.txt'; return open(p, encoding='utf-8').read().strip() if os.path.exists(p) else ''
    if SPEECH and cache('speech'): body += '\nSPEECH (what people say, auto-transcribed; names may be misheard):\n' + cache('speech') + '\n'
    if CAM and cache('cam'):          # a camera move cannot cross a cut (see.py's cuts are already in the notes)
        cuts = [float(m[1]) for m in re.finditer(r'(?m)^([\d.]+) cut', body)]
        keep = [l for l in cache('cam').splitlines() if not any(float(l.split()[0]) < u < float(l.split()[0]) + float(l.split()[1].lstrip('+').rstrip('s')) for u in cuts)]
        cam_text = '\n'.join(keep)
    if CAM and cache('cam') and cam_text: body += '\nCAMERA (measured camera moves: second +duration; zoom box x0,y0,x1,y1 = part of the screen the camera moved to, 0-1 across/down, on the picture at the start of a zoom in / end of a zoom out; moving = zoomed while moving away; pan/tilt N = screens travelled):\n' + cam_text + '\n'
    tx = []
    if TXT or BURST:
        import txtnotes; tx = txtnotes.for_pack(name)
    if TXT and tx: body += '\nTEXT ON SCREEN (read by OCR where a usually-still part of the screen changed; txt[second, how long, text]; may misspell):\n' + '\n'.join(f"txt[{t}, {d}, '{s_}']" for t, d, s_, _ in tx) + '\n'
    cap = cv2.VideoCapture(path); fps0 = cap.get(5)
    def full(t): cap.set(1, round(t*fps0)); ok, f = cap.read(); return f if ok else None
    # close-ups: lay crops left to right on 112-high rows, 840 wide
    ccap = CLOSE_TOKENS * budget / 3000; body0 = body          # with TXT/BURST the close-ups pay for the text: no small picture is lost
    ref = f"{HERE}/packs_dflt/{name}.times"; nref = len(open(ref).read().split()) if (TXT or BURST or CAM or SPEECH) and os.path.exists(ref) else 0
    while True:
        body = body0
        crops, x, rows, seen = [], 0, 1, []
        first = [(t + .5, round(b[0]*W), round(b[2]*H), max(28, round((b[1]-b[0])*W)), max(28, round((b[3]-b[2])*H)), 1.) for t, d, s_, b in tx if b and (b[1]-b[0])*(b[3]-b[2]) <= .15] if BURST else []   # wide boxes = scattered cells, not one piece of text
        for t, cx, cy, w, h, v in first + closeups(name):
            f = full(t)
            if f is None: continue
            f = cv2.resize(f, (W, H), interpolation=3)
            if HALO: px_, py_ = round(w*HALO), round(h*HALO); cx, cy = max(0, cx-px_), max(0, cy-py_); w, h = min(W-cx, w+2*px_), min(H-cy, h+2*py_)
            c = f[cy:cy+h, cx:cx+w]
            sig = cv2.resize(cv2.cvtColor(c, 6), (24, 24), interpolation=3).astype(np.float32).ravel(); sig = (sig - sig.mean()) / (sig.std() + 1e-6)
            if SKIP_SHOWN and any(float(sig @ o) / sig.size > .8 for o in seen): continue     # already close-upped: same picture again
            seen.append(sig); s = 112/h if h > 112 else 1.; c = cv2.resize(c, (max(84, round(w*s)), 112 if h >= 90 else h), interpolation=3)
            cw = math.ceil(c.shape[1]/28)*28
            if x + cw > 840: rows, x = rows+1, 0
            if tok(840, rows*112) > ccap or len(crops) >= CLOSE_N: rows -= x == 0; break
            crops.append((t, cx+w/2, cy+h/2, c, x, rows-1)); x += cw
        ctok = 0
        if crops:
            rows = crops[-1][5]+1; wide = 840 if rows > 1 else crops[-1][4]+math.ceil(crops[-1][3].shape[1]/28)*28
            img = np.zeros((rows*112, wide, 3), np.uint8); order = sorted(range(len(crops)), key=lambda i: crops[i][0]); lab = {i: chr(65+k) for k, i in enumerate(order)}; lines = []
            for i, (t, cx, cy, c, px, ry) in enumerate(crops):
                c = c.copy(); cv2.rectangle(c, (0, 0), (14, 15), (0, 0, 0), -1); cv2.putText(c, lab[i], (2, 12), 0, .45, (0, 255, 255), 1); img[ry*112:ry*112+c.shape[0], px:px+c.shape[1]] = c
            lines = [f'{lab[i]} {crops[i][0]:.1f}s at {crops[i][1]/W:.2f},{crops[i][2]/H:.2f}' for i in order]
            if LINKS:
                def link(m):
                    t, rest = float(m[1]), m[0]; xy = re.search(r' ([\d.]+),([\d.]+) ', rest + ' ')
                    for i in order:
                        ct, cx, cy = crops[i][0], crops[i][1]/W, crops[i][2]/H
                        if abs(ct - t) <= 1. and (xy is None or abs(float(xy[1])-cx) < .25 and abs(float(xy[2])-cy) < .25): return rest + f' -> close-up {lab[i]}'
                    return rest
                a = body.index('PICTURE EVENTS'); b = body.find('SOUND', a)
                body = body[:a] + re.sub(r'(?m)^([\d.]+) .*$', link, body[a:b]) + body[b:]
            cv2.imwrite(out+'/closeups.png', img); ctok = tok(wide, rows*112); body += '\nCLOSE-UPS (closeups.png: full-size piece of the screen, when, where):\n' + '\n'.join(lines) + '\n'
        text = 'Small pictures are in time order, each stamped with its second. They are closer together where more changes.\n' + ('Big pictures (bigN.png) are larger copies of moments where small pictures lose the most detail, also stamped with their second.\n' if BIG else '') + pack.LEGEND + body
        left = budget - ctok - pack.text_tokens(text); m = 0
        while BIG and big_tok(m+1) <= BIG * left: m += 1
        bigs = big_moments(name, m)
        for k in range(0, len(bigs), 12):
            g = bigs[k:k+12]; sh = np.zeros((math.ceil(len(g)/BCOLS)*BH, min(BCOLS, len(g))*BW, 3), np.uint8)
            for j, t in enumerate(g):
                f = full(t); p = cv2.resize(f, (BW, BH), interpolation=3); s_ = f'{t:.1f}'; cv2.putText(p, s_, (4, 16), 0, .5, (0, 0, 0), 3); cv2.putText(p, s_, (4, 16), 0, .5, (255, 255, 255), 1)
                sh[j//BCOLS*BH:j//BCOLS*BH+BH, j%BCOLS*BW:j%BCOLS*BW+BW] = p
            cv2.imwrite(f'{out}/big{k//12+1}.png', sh)
        left -= big_tok(len(bigs)); n = 1
        while sheets(n+1) <= left: n += 1
        if n >= nref or ccap <= 0: break
        ccap -= 120
    T, F, fps = see.load(path, 0, 1e9); step = max(1, round(fps/RATE)); c = np.arange(0, len(T), step); D = distances([cv2.resize(F[i], (80, 45), interpolation=3) for i in c])
    D[:, 0] -= 1e-6
    sound = sorted({float(m[1]) for m in re.finditer(r'^\s*([\d.]+)\s+(?:hit|build|DROP|quiet|settles|silence)', body[body.find('SOUND'):], re.M)}) if SOUND_PICKS else []
    first = sorted({min(len(c)-1, int(np.searchsorted(T[c], u + .2))) for u in sound})[:max(0, n//4)]
    if SHOT_STARTS:
        cuts = [float(m[1]) for m in re.finditer(r'^\s*([\d.]+)\s+cut', body, re.M)]
        cand = sorted({min(len(c)-1, int(np.searchsorted(T[c], u + .2))) for u in cuts} - set(first))
        room = max(0, n//2 - len(first)); pick = []
        left0 = D[:, first].min(1) if first else np.ones(len(D))
        while cand and len(pick) < room:                     # too many shots: keep the ones that show the most unseen screen
            g = [np.maximum(left0 - D[:, j], 0).sum() for j in cand]; j = cand.pop(int(np.argmax(g))); pick.append(j); left0 = np.minimum(left0, D[:, j])
        first = sorted(set(first) | set(pick) | {int(np.searchsorted(T[c], .1))})
    S = cover(D, min(n, len(c)), first); ims = []
    open(out.rstrip('/')+'.times', 'w').write(' '.join(f'{T[c[i]]:.2f}' for i in S))
    for i in S:
        f = full(T[c[i]]); p = cv2.resize(f, (TW, TH), interpolation=3); s = f'{T[c[i]]:.1f}'; cv2.putText(p, s, (3, 12), 0, .38, (0, 0, 0), 3); cv2.putText(p, s, (3, 12), 0, .38, (255, 255, 255), 1); ims.append(p)
    for k in range(0, len(ims), COLS*ROWS):
        g = ims[k:k+COLS*ROWS]; sh = np.zeros((math.ceil(len(g)/COLS)*TH, min(COLS, len(g))*TW, 3), np.uint8)
        for j, p in enumerate(g): sh[j//COLS*TH:j//COLS*TH+TH, j%COLS*TW:j%COLS*TW+TW] = p
        cv2.imwrite(f'{out}/sheet{k//(COLS*ROWS)+1}.png', sh)
    open(out+'/notes.txt', 'w', encoding='utf-8').write(text); total = sheets(len(S))+ctok+pack.text_tokens(text)+big_tok(len(bigs))
    print(f'{name}: {len(S)} pictures, {len(crops)} close-ups ({ctok} tok), text {pack.text_tokens(text)}, total {total}; biggest gap {np.diff([0]+[float(T[c[i]]) for i in S]+[80]).max():.1f} s', flush=True)

if __name__ == '__main__':
    for nm in (clips() if sys.argv[1] == "all" else sys.argv[1:]): build(nm, int(os.environ.get("BUDGET", 3000)))
