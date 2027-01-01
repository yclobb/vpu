"""TEST20 packs from footage/test20/cNN (vpu_clip.py output). Three conditions, each as contact sheets (4x4 of 320x180, time stamped):
  FULL  = 1 frame a second, no cap               (the 'read the whole video' baseline)
  PLAIN = evenly spaced frames, BUDGET tokens
  VPU   = live vl.txt + al.txt text + frames at events (0.3 s after) then evenly spread, same BUDGET in total
Image tokens = ceil(w/28)*ceil(h/28); text tokens ~ chars/3.5.   python test20_packs.py [BUDGET]"""
import sys, os, glob, math, cv2, numpy as np
R = os.environ.get('ROOT', '../footage/test20'); BUD = int(sys.argv[1]) if len(sys.argv) > 1 else 3000; V2 = os.environ.get('V2') == '1'   # V2=1: compact/fixed text from R/v2/cNN, written to packs/VPU2 only
def tok_img(w, h): return math.ceil(w / 28) * math.ceil(h / 28)
def sheets(fr, out):
    n = 0; tok = 0
    for i in range(0, len(fr), 16):
        g = fr[i:i + 16]; rows = math.ceil(len(g) / 4); cols = min(4, len(g)); S = np.zeros((rows * 180, cols * 320, 3), np.uint8)
        for j, (t, p) in enumerate(g):
            im = cv2.imread(p); cv2.putText(im, f'{t:.1f}s', (4, 18), 0, .55, (0, 0, 0), 3); cv2.putText(im, f'{t:.1f}s', (4, 18), 0, .55, (255, 255, 255), 1)
            S[j // 4 * 180:(j // 4 + 1) * 180, j % 4 * 320:(j % 4 + 1) * 320] = im
        cv2.imwrite(f'{out}/sheet{n + 1}.png', S); n += 1; tok += tok_img(S.shape[1], S.shape[0])
    return tok
def pick_even(fr, k):
    if k >= len(fr): return fr
    return [fr[round(i * (len(fr) - 1) / max(1, k - 1))] for i in range(k)]
rows = []
for d in sorted(glob.glob(f'{R}/c[0-9][0-9]')):
    c = os.path.basename(d); fr = sorted((float(os.path.basename(p)[:-4]), p) for p in glob.glob(f'{d}/frames/*.jpg'))
    if not fr: continue
    T = f'{R}/v2/{c}' if V2 else d
    vl = [l for l in open(f'{T}/vl.txt', encoding='utf-8') if not l.startswith(('stopped', '0.0')) and 'NOW WATCHING' not in l and 'Watching:' not in l]
    al = open(f'{T}/al.txt', encoding='utf-8').read()
    text = ('KEY: cut = new shot; appear x,y = something new shows up in part of the screen and stays (x,y 0-1 across,down); flash = brief spot; ~ = last 2 s of sound: level, mix (bass/lead/full), up/down, hits per s; DROP/build/quiet/settles = music sections\n' if V2 or 'test20' not in R else '') + 'PICTURE EVENTS (seconds, from a live watcher):\n' + ''.join(vl) + '\nSOUND (seconds, from a live listener):\n' + al
    ttok = round(len(text) / 3.5); per = 4 * 7 * 0 + tok_img(1280, 720) / 16          # ~ tokens per frame inside a full sheet
    out = {k: f'{R}/packs/{k}/{c}' for k in (('VPU2',) if V2 else ('FULL', 'PLAIN', 'VPU'))}
    for o in out.values(): os.makedirs(o, exist_ok=True); [os.remove(p) for p in glob.glob(f'{o}/*')]
    sec = [x for x in fr if abs(x[0] - round(x[0])) < .26]                       # 1 a second
    tf = 0 if V2 else sheets(sec, out['FULL'])
    kp = int(BUD // per); tp = 0 if V2 else sheets(pick_even(fr, kp), out['PLAIN'])
    kv = max(4, int((BUD - ttok) // per)); ev = sorted({float(l.split()[0]) + .3 for l in vl if l.split() and l.split()[0][0].isdigit()})
    ch = []
    for t in ev:
        f = min(fr, key=lambda x: abs(x[0] - t))
        if f not in ch and all(abs(f[0] - y[0]) > 1.5 for y in ch): ch.append(f)
    if len(ch) > kv // 2:                                       # too many events: keep the ones whose new state LASTS longest
        nxt = {f: min([y[0] for y in ch if y[0] > f[0]] + [fr[-1][0]]) - f[0] for f in ch}   # (was even-index: a budget change re-drew which survived)
        ch = sorted(sorted(ch, key=lambda f: -nxt[f])[:kv // 2])
    rest = [f for f in pick_even(fr, kv) if all(abs(f[0] - y[0]) > .9 for y in ch)]
    ch = sorted(ch + pick_even(rest, kv - len(ch)))
    VK = 'VPU2' if V2 else 'VPU'; tv = sheets(ch, out[VK]); open(f"{out[VK]}/vpu.txt", 'w', encoding='utf-8').write(text)
    if V2: rows.append((c, tf, len(sec), tp, kp, tv + ttok, len(ch), ttok)); continue
    kd = f'{R}/packs/KEY/{c}'; os.makedirs(kd, exist_ok=True); [os.remove(p) for p in glob.glob(f'{kd}/*')]      # quiz writer: every 2 fps frame, smaller
    for i in range(0, len(fr), 20):
        g = fr[i:i + 20]; S = np.zeros((math.ceil(len(g) / 5) * 135, 5 * 240, 3), np.uint8)
        for j, (t, p) in enumerate(g):
            im = cv2.resize(cv2.imread(p), (240, 135), interpolation=cv2.INTER_AREA); cv2.putText(im, f'{t:.1f}s', (3, 15), 0, .45, (0, 0, 0), 3); cv2.putText(im, f'{t:.1f}s', (3, 15), 0, .45, (255, 255, 255), 1)
            S[j // 5 * 135:(j // 5 + 1) * 135, j % 5 * 240:(j % 5 + 1) * 240] = im
        cv2.imwrite(f'{kd}/sheet{i // 20 + 1}.png', S)
    import shutil; shutil.copy(f'{d}/audio.tsv', kd)
    rows.append((c, tf, len(sec), tp, kp, tv + ttok, len(ch), ttok))
print('clip  FULL tok(frames)  PLAIN tok(frames)  VPU tok(frames, text tok)')
for r in rows: print(f'{r[0]}  {r[1]:6d} ({r[2]:3d})     {r[3]:5d} ({r[4]:3d})      {r[5]:5d} ({r[6]:3d}, {r[7]})')
