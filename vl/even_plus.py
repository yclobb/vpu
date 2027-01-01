"""Hybrid v3 (Lucas 12-13): evenly spaced SMALL frames for WHAT, plus what frames can't show: when the view stands
still (here), scene changes and flashes (sudden.py, one detector), on-screen text (says.py). Nothing here knows any game.
  python even_plus.py VIDEO T0 T1 OUTDIR [--every 1.5]      (seconds between frames; 1.5 = Lucas 12-13)"""
import sys, os, math, argparse, cv2, numpy as np, scenes, when_to_look as W

def events(T, S, fps, hold=2.0, ratio=1/3):
    """jump = the picture changes at once; still = movement under a third of this video's usual for `hold` s or more"""
    keep, scenes.sig = scenes.sig, lambda s: s
    try: M = scenes.markers(enumerate(S), fps)
    finally: scenes.sig = keep
    E = []; k = round(fps)
    for t, m in M:
        if m == '!scene change': E.append([T[0] + t, T[0] + t, 'jump'])
        elif 'return' in m and E: E[-1][1:] = [T[0] + t, 'flash']
    if len(S) <= k: return sorted(E)                                                         # under a second: nothing to compare
    d = np.array([scenes.dist(S[i], S[i - k]) for i in range(k, len(S))]); step = np.array([0] + [scenes.dist(S[i], S[i - 1]) for i in range(1, len(S))])
    cross = np.array([step[i - k + 1:i + 1].max() > .12 for i in range(k, len(S))])          # this second contains a picture jump (scenes.py's floor)
    # 6e-3: a frozen picture still measures ~0.003 from compression; the slowest whole-view movement tried, 0.03
    q = ~cross & (d <= max(ratio * np.median(d[~cross]), 6e-3)) if (~cross).any() else cross & False; i = 0
    while i < len(q):
        j = i
        while j < len(q) and q[j]: j += 1
        if (j - i + k) / fps >= hold and j > i: E.append([T[i], T[min(j + k - 1, len(T) - 1)], 'still'])
        i = max(j, i + 1)
    return sorted(E)

def text(E):
    f = lambda a, b: f'{a:.0f}' if round(a) == round(b) else f'{a:.0f}-{b:.0f}'
    return 'view stands still (s; things in it may move): ' + (', '.join(f(a, b) for a, b, k in E if k == 'still') or 'never')

def tile(f, w, h):
    """shrink to fit; other shapes (portrait, 4:3) get black bars instead of being squashed"""
    H, W_ = f.shape[:2]; r = min(w / W_, h / H); a, b = round(W_ * r), round(H * r)
    if w - a <= 2 and h - b <= 2: return cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
    o = np.zeros((h, w, 3), np.uint8); x, y = (w - a) // 2, (h - b) // 2; o[y:y + b, x:x + a] = cv2.resize(f, (a, b), interpolation=cv2.INTER_AREA); return o

def grab(path, ts, w, h):
    c = cv2.VideoCapture(path); vf = c.get(5); out = []
    for t in ts:
        c.set(1, min(round(t * vf), int(c.get(7)) - 1)); ok, f = c.read(); out.append(tile(f, w, h) if ok else np.zeros((h, w, 3), np.uint8))
    return out

def frames(path, ts, out, w=320, h=180, cols=5, workers=8):
    """320x180 is the size the 15/15 quiz was read at; don't change it without re-testing answers"""
    from concurrent.futures import ThreadPoolExecutor
    ts = list(ts)
    with ThreadPoolExecutor(workers) as ex: G = [g for p in ex.map(lambda x: grab(path, x, w, h), [list(x) for x in np.array_split(ts, min(workers, len(ts)))]) for g in p]
    for f, t in zip(G, ts):
        lab = f'{t:.0f}s' if ts[-1] > 60 else f'{t:.1f}s'
        cv2.putText(f, lab, (5, 17), 0, .5, (0, 0, 0), 4); cv2.putText(f, lab, (5, 17), 0, .5, (0, 255, 255), 1)
    while len(G) % cols: G.append(np.zeros_like(G[0]))
    os.makedirs(out, exist_ok=True)
    for n in os.listdir(out):
        if n.startswith('sheet_') and n.endswith('.png'): os.remove(os.path.join(out, n))      # no left-over sheets from an earlier, longer video
    def save(s):
        im = np.vstack([np.hstack(G[r:r + cols]) for r in range(s, min(s + cols * 5, len(G)), cols)]); cv2.imwrite(f'{out}/sheet_{s // (cols * 5)}.png', im)
        return math.ceil(im.shape[1] / 28) * math.ceil(im.shape[0] / 28)
    with ThreadPoolExecutor(workers) as ex: return sum(ex.map(save, range(0, len(G), cols * 5)))

if __name__ == '__main__':
    import time
    from concurrent.futures import ThreadPoolExecutor
    p = argparse.ArgumentParser(); p.add_argument('video'); p.add_argument('t0', type=float); p.add_argument('t1', type=float); p.add_argument('out'); p.add_argument('--every', type=float, default=1.5); p.add_argument('--no-text', action='store_true'); a = p.parse_args()
    w = time.time(); c = cv2.VideoCapture(a.video); end = min(a.t1, c.get(7) / max(c.get(5), 1e-9)); c.release()
    if end <= a.t0: sys.exit(f'cannot read {a.video}, or it ends before {a.t0}s')
    ts = np.arange(a.t0, end, a.every)
    with ThreadPoolExecutor(1) as ex:                                  # pictures and scan at the same time
        pics = ex.submit(frames, a.video, ts, a.out); T, S, fps = W.sigs(a.video, a.t0, end, 10.); x = text(events(T, S, fps)); tok = pics.result()
    open(f'{a.out}/times.txt', 'w').write(x + '\n')
    print(f'{len(ts)} frames, {tok} tok + text ~{len(x) // 3} tok; {end - a.t0:.0f}s of video in {time.time() - w:.1f}s'); print(x)
    import sudden                                                        # slower layers: everything above is already usable
    sys.stdout.flush(); w = time.time(); x = sudden.text(sudden.find(a.video, a.t0, end)); open(f'{a.out}/sudden.txt', 'w').write(x + '\n')
    print(f'scene changes + flashes ~{len(x) // 3} tok, {time.time() - w:.1f}s more -> {a.out}/sudden.txt', flush=True)
    if not a.no_text:
        import says
        w = time.time(); x = says.says(a.video, a.t0, end)[0]; open(f'{a.out}/text.txt', 'w', encoding='utf-8').write(x + '\n')
        print(f'screen text ~{len(x) // 3} tok, {time.time() - w:.1f}s more -> {a.out}/text.txt')
