"""VPU3 packs: T1 (repeated sound summary lines merged into ranges) + two tile sizes.
Rule for where a tile goes: a frame where something NEW just became visible (0.3 s after a cut / appear / flash) gets a BIG
tile (320x180, ~75 tok); context frames spread evenly in between get SMALL tiles (240x135, ~43 tok). Big tiles take at most
BIGSHARE of the image budget, chosen by how long the new state lasts. General: uses only the detector's own events.
  ROOT=../footage/test21 python vpu3_packs.py [BUDGET=3000]   -> ROOT/packs/VPU3/cNN (sheets + vpu.txt)"""
import sys, os, glob, math, re, cv2, numpy as np
R = os.environ.get('ROOT', '../footage/test21'); BUD = int(sys.argv[1]) if len(sys.argv) > 1 else 3000; BIGSHARE = float(os.environ.get('BIGSHARE', .4)); DELTA = os.environ.get('DELTA') == '1'; AL = os.environ.get('AL', 'al.txt'); OUTN = os.environ.get('OUTN', 'VPU3')   # BIGSHARE=0 -> control: even small tiles only
def tok_img(w, h): return math.ceil(w / 28) * math.ceil(h / 28)
BIG = tok_img(1280, 720) / 16; SMALL = tok_img(1200, 540) / 20          # per-tile cost inside a full sheet

def merge_sound(al):
    """T1: consecutive plain '~ LEVEL MIX N/s' lines with the same level+mix -> 'A-B ~ LEVEL MIX lo-hi/s'. Lines with up/down,
    band moves or any other word stay as they are, so every change keeps its time."""
    out, run = [], None
    def flush():
        if run: out.append(f"{run[1]:g}-{run[2] + 2:g} ~ {run[0][0]} {run[0][1]} " + (f"{min(run[3])}-{max(run[3])}/s" if min(run[3]) != max(run[3]) else f"{run[3][0]}/s") if run[2] > run[1] else f"{run[1]:g} ~ {run[0][0]} {run[0][1]} {run[3][0]}/s")
    for l in al.splitlines():
        m = re.match(r'\s*([\d.]+)\s+~ (\w+) (\w+)' + (r'(?: up| down)?' if DELTA else '') + r' (\d+)/s\s*$', l)
        if m:
            k, t, h = (m.group(2), m.group(3)), float(m.group(1)), int(m.group(4))
            if run and run[0] == k and t - run[2] <= 2.01: run[2] = t; run[3].append(h); continue
            flush(); run = [k, t, t, [h]]; continue
        flush(); run = None; out.append(' '.join(l.split()))
    flush(); return '\n'.join(out) + '\n'

def sheets(fr, out, big):
    n = tok = 0; W, H, C, per = (320, 180, 4, 16) if big else (240, 135, 5, 20)
    for i in range(0, len(fr), per):
        g = fr[i:i + per]; S = np.zeros((math.ceil(len(g) / C) * H, min(C, len(g)) * W, 3), np.uint8)
        for j, (t, p) in enumerate(g):
            im = cv2.resize(cv2.imread(p), (W, H), interpolation=cv2.INTER_AREA); s = .55 if big else .45
            cv2.putText(im, f'{t:.1f}s', (4, 18), 0, s, (0, 0, 0), 3); cv2.putText(im, f'{t:.1f}s', (4, 18), 0, s, (255, 255, 255), 1)
            S[j // C * H:(j // C + 1) * H, j % C * W:(j % C + 1) * W] = im
        name = f"{'big' if big else 'small'}{n + 1}.png"; cv2.imwrite(f'{out}/{name}', S); n += 1; tok += tok_img(S.shape[1], S.shape[0])
    return tok

def pick_even(fr, k): return fr if k >= len(fr) else [fr[round(i * (len(fr) - 1) / max(1, k - 1))] for i in range(k)]

rows = []
for d in sorted(glob.glob(f'{R}/c[0-9][0-9]')):
    c = os.path.basename(d); fr = sorted((float(os.path.basename(p)[:-4]), p) for p in glob.glob(f'{d}/frames/*.jpg'))
    vl = [l for l in open(f'{d}/vl.txt', encoding='utf-8') if l[:1].isdigit() and 'Watching:' not in l and not l.startswith('0.0')]
    al = merge_sound(open(f'{d}/{AL}', encoding='utf-8').read())
    SHORT = ('KEY (s = seconds): cut = new shot (black/white = to a blank screen); appear x,y = something new stays (0-1 across, down); '
             'flash = brief spot; ~ = sound over that span: level, mix, up/down, hits/s, a band that moved alone; silence Ns; '
             'bpm, DROP/build/quiet/settles = music (only given when there is a beat).\n')
    head = ('KEY: cut = new shot (cut black/white = to a blank screen); appear x,y = something new shows up in part of the screen and stays '
            '(x,y 0-1 across,down); flash = brief spot; ~ = sound over that span: level, mix (bass/lead/full), up/down, hits per s, '
            'and any band that moved on its own; silence Ns = near-total silence; DROP/build/quiet/settles = music sections. '
            + ('Big pictures = moments right after something new appeared; small pictures = in between.' + (' Frames that looked the same as the one before are left out.' if DELTA else '') if BIGSHARE > 0 else '') + '\n')
    text = (SHORT if os.environ.get('KEYS') == 'short' else head) + 'PICTURE EVENTS (seconds):\n' + ''.join(vl) + '\nSOUND (seconds):\n' + al
    ttok = round(len(text) / 3.5); img = BUD - ttok
    ev = sorted({float(l.split()[0]) + .3 for l in vl})
    big = []
    for t in ev:
        f = min(fr, key=lambda x: abs(x[0] - t))
        if f not in big and all(abs(f[0] - y[0]) > 1.5 for y in big): big.append(f)
    nb = int(BIGSHARE * img // BIG)
    if len(big) > nb:
        nxt = {f: min([y[0] for y in big if y[0] > f[0]] + [fr[-1][0]]) - f[0] for f in big}
        big = sorted(sorted(big, key=lambda f: -nxt[f])[:nb])
    ns = int((img - len(big) * BIG) // SMALL)
    pool = [f for f in fr if all(abs(f[0] - y[0]) > .9 for y in big)]
    if DELTA:                                                            # picture delta: drop a frame that is ~the same as the last one kept
        g = {f: cv2.resize(cv2.imread(f[1]), (64, 36)).astype(np.int16) for f in fr}
        def thin(c):
            out = []
            for f in c:
                ref = max([y for y in out + big if y[0] < f[0]], default=None, key=lambda y: y[0])
                if ref is None or np.abs(g[f] - g[ref]).mean() >= 3: out.append(f)
            return out
        k = ns; small = thin(pick_even(pool, k))
        while len(small) < ns and k < len(pool): k += 2; small = thin(pick_even(pool, k))
        small = small[:ns] if len(small) <= ns else pick_even(small, ns)
    else: small = pick_even(pool, ns)
    def cost(n, bg):                                                     # real sheet tokens (partial sheets still pay their full row width)
        W, H, C, per = (320, 180, 4, 16) if bg else (240, 135, 5, 20); t = 0
        for i in range(0, n, per): g = min(per, n - i); t += tok_img(min(C, g) * W, math.ceil(g / C) * H)
        return t
    while small and cost(len(big), True) + cost(len(small), False) > img:
        small = pick_even(small, len(small) - 1)
    o = f'{R}/packs/{OUTN}/{c}'; os.makedirs(o, exist_ok=True); [os.remove(p) for p in glob.glob(f'{o}/*')]
    tb = sheets(big, o, True) if big else 0; ts = sheets(small, o, False) if small else 0
    open(f'{o}/vpu.txt', 'w', encoding='utf-8').write(text)
    open(f'{o}/times.txt', 'w').write(' '.join(f'{f[0]:g}' for f in sorted(big + small)))   # which frames went in (not given to readers)
    rows.append((c, tb + ts + ttok, len(big), len(small), ttok))
print('clip   tok  big small text');
for r in rows: print(f'{r[0]}  {r[1]:5d}  {r[2]:3d}  {r[3]:4d}  {r[4]:4d}')
print('mean frames %.1f, mean tok %.0f' % (np.mean([r[2] + r[3] for r in rows]), np.mean([r[1] for r in rows])))
