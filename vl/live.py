"""LIVE VPU: watches as it happens. Keeps only the last seconds in memory, saves no video. Same detector as sudden.py.
  python live.py screen SECONDS            only while a YouTube, Geometry Dash or Roblox window is in front
  python live.py FILE SECONDS [START]      a video played at real speed (to test against the normal version)
Writes OUT/vl.txt (a line per event, with how late it was) and OUT/now.png (the last 10 s, two pictures a second, overwritten).
Also OUT/big/: the same pictures at full size for the last 30 s, so Claude can open one to see the art; deleted at the end.
  python live.py look HH:MM:SS.s OUT.png [X Y]   the whole picture nearest that time (~1000 tokens), or one spot of it at original size
  OUT/new.png + new.txt: only what Claude has NOT seen (kept fresh); sh look.sh takes it and marks it seen in memory/session/<date>/short-term"""
import sys, os, glob, time, threading, collections, cv2, numpy as np, sudden as S, even_plus as E
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'memory')); import mdtree as M
SAME = 3.0                                                   # mean grey change (0-255, 80x45) under this = nothing new in the picture
OUT = '../footage/live'; FPS = 12; KEEP = 2.5; KEEPBIG = False

def screen():
    import ctypes; from ctypes import wintypes; from PIL import ImageGrab
    u = ctypes.windll.user32; u.SetProcessDPIAware()
    def grab():
        h = u.GetForegroundWindow(); b = ctypes.create_unicode_buffer(300); u.GetWindowTextW(h, b, 300); s = b.value.lower()
        if not ('youtube' in s or ('whatnot' in s and 'chrome' in s) or s.startswith('geometry dash') or s == 'roblox') or u.IsIconic(h): return None, None
        r = wintypes.RECT(); u.GetWindowRect(h, ctypes.byref(r)); box = (max(0, r.left), max(0, r.top), min(u.GetSystemMetrics(0), r.right), min(u.GetSystemMetrics(1), r.bottom))
        return b.value, cv2.cvtColor(np.asarray(ImageGrab.grab(bbox=box)), cv2.COLOR_RGB2BGR)
    return grab

def video(path, start):
    c = cv2.VideoCapture(path); vf = c.get(5); c.set(1, round(start * vf)); t0 = time.time(); pos = [0, None]
    def grab():
        want = int((time.time() - t0) * vf) + 1
        while pos[0] < want:
            ok, f = c.read(); pos[0] += 1
            if not ok: return None, None
            pos[1] = f
        return os.path.basename(path), pos[1].copy()
    return grab

def run(grab, seconds, show=lambda t: time.strftime('%H:%M:%S', time.localtime(t)) + f'.{int(t % 1 * 10)}'):
    sess = M.Memory().session('live ' + time.strftime('%Y-%m-%d'), 'watching the screen live'); os.makedirs(OUT, exist_ok=True); open(f'{OUT}/video.txt', 'w').write(sess.root)
    log = open(f'{OUT}/vl.txt', 'w', encoding='utf-8', buffering=1); buf = collections.deque(); pics = collections.deque(maxlen=60); evs = collections.deque(maxlen=200); seen = [0.0]; lock = threading.Lock(); t0 = time.time(); on = [True]; title = [None]; n = [0]; vid = [None]
    def say(x): log.write(x + '\n'); print(x.encode('ascii', 'replace').decode(), flush=True)
    big = collections.deque(); clear = lambda: [os.remove(x) for x in glob.glob(f'{OUT}/big/*')]; os.makedirs(f'{OUT}/big', exist_ok=True); clear()
    def keep():
        while on[0] or big:
            if not big: time.sleep(.05); continue
            t, f = big.popleft(); cv2.imwrite(f"{OUT}/big/{show(t).replace(':', '-')}.jpg", f, [1, 92])
            for x in sorted(glob.glob(f'{OUT}/big/*'), key=os.path.getmtime)[:-60]: os.remove(x)
    threading.Thread(target=keep, daemon=True).start()
    def eye():
        last = 0
        while time.time() < t0 + seconds:
            a = time.time(); w, f = grab(); t = (a + time.time()) / 2
            if f is None:
                with lock: buf.clear()
                title[0] = None; time.sleep(.3); continue
            if w != title[0]:
                with lock: buf.clear()
                title[0] = w; say(f'{show(t)} Watching: {w}'); vid[0] = sess.video(w[:60], about='watched live')
            with lock: buf.append((t, cv2.resize(f, (S.W, S.H), interpolation=cv2.INTER_AREA)))
            n[0] += 1
            while buf and buf[0][0] < t - KEEP: 
                with lock: buf.popleft()
            if t - last >= .48:
                last = t; tl = E.tile(f, 320, 180); pics.append((t, tl, cv2.resize(cv2.cvtColor(tl, cv2.COLOR_BGR2GRAY), (80, 45), interpolation=cv2.INTER_AREA).astype(np.int16))); big.append((t, f))
            time.sleep(max(0, 1 / FPS - (time.time() - a)))
        on[0] = False
    def draw_new(ps, es):
        """OUT/new.png = only what Claude has not seen (after seen.txt in the video's short-term memory), kept fresh so reading costs nothing."""
        if True:
            sp = os.path.join(sess.st, 'seen.txt')                          # the session's short-term: seen belongs to the viewer
            if os.path.exists(sp):
                try: seen[0] = max(seen[0], float(open(sp).read()))       # seen belongs to the viewer: survives title changes
                except ValueError: pass
        ps = [p for p in ps if p[0] > seen[0]]; es = [x for x in es if x[0] > seen[0]]
        keep, prev = [], None
        for t, tl, g in ps:
            hit = any(abs(t - te) < .5 for te, _ in es)
            if prev is None or hit or np.abs(g - prev).mean() >= SAME: keep.append((t, tl, hit)); prev = g
        if len(keep) > 20:
            ei = [i for i, k in enumerate(keep) if k[2]][:20]; rest = [i for i in range(len(keep)) if i not in ei]
            keep = [keep[i] for i in sorted(set(ei + [rest[round(j * (len(rest) - 1) / max(1, 19 - len(ei)))] for j in range(20 - len(ei))]))]
        if not keep: return
        P = [tl.copy() for _, tl, _ in keep]
        for p, (t, _, _) in zip(P, keep): cv2.putText(p, show(t), (5, 17), 0, .5, (0, 0, 0), 4); cv2.putText(p, show(t), (5, 17), 0, .5, (0, 255, 255), 1)
        while len(P) % 5: P.append(np.zeros_like(P[0]))
        cv2.imwrite(f'{OUT}/newtmp.png', np.vstack([np.hstack(P[i:i + 5]) for i in range(0, len(P), 5)]))
        tok = 58 * -(-180 * (len(P) // 5) // 28)
        txt = f"upto {ps[-1][0]:.3f}\nseen {seen[0]:.3f}\n{len(ps)} new pictures, {len(keep)} kept, ~{tok} tok\n" + ''.join(x + '\n' for _, x in es)
        try: os.replace(f'{OUT}/newtmp.png', f'{OUT}/new.png'); open(f'{OUT}/new.txt', 'w', encoding='utf-8').write(txt)
        except PermissionError: pass
    threading.Thread(target=eye, daemon=True).start(); done = t0; drawn = 0
    while on[0]:
        time.sleep(.1)
        with lock: b = list(buf)
        if len(b) >= 10:
            T = np.array([t for t, _ in b]); F = np.stack([f for _, f in b]); fps = (len(T) - 1) / (T[-1] - T[0])
            for e in S.events(T, F, fps):
                if max(done + .15, T[0] + 1.0) < e['t'] <= T[-1] - .3:      # 1 s of history (else the old picture looks new: the 3 s fakes), .3 s of after
                    done = e['t']; at = ((' ' + S.colour(e['c'])) if S.colour(e['c']) in ('black', 'white') else '') if e['kind'] == 'scene change' else f" {e['x']:.2f},{e['y']:.2f} {S.colour(e['c'])}"   # cut black/white: what it cut TO when that is a blank screen
                    say(f"{show(e['t'])} {'cut' if e['kind'] == 'scene change' else e['kind']}{at}")      # compact VL: lag is logged by think.sh, not per line
                    if vid[0]: vid[0].note_event(e['t'], f"{show(e['t'])} {e['kind']}{at}")
                    evs.append((e['t'], f"{show(e['t'])} {e['kind']}{at}"))
        if pics and pics[-1][0] > drawn:
            drawn = pics[-1][0]; Q = list(pics)[-20:]; P = [p.copy() for _, p, _ in Q]
            draw_new(list(pics), list(evs))
            for p, (t, _, _) in zip(P, Q): cv2.putText(p, show(t), (5, 17), 0, .5, (0, 0, 0), 4); cv2.putText(p, show(t), (5, 17), 0, .5, (0, 255, 255), 1)
            while len(P) % 5: P.append(np.zeros_like(P[0]))
            cv2.imwrite(f'{OUT}/tmp.png', np.vstack([np.hstack(P[i:i + 5]) for i in range(0, len(P), 5)]))
            try: os.replace(f'{OUT}/tmp.png', f'{OUT}/now.png')
            except PermissionError: pass                                   # being read right now; next second
    time.sleep(.5); KEEPBIG or clear(); say(f'stopped; looked {n[0] / seconds:.1f} times a second')

def look(when, out, x=None, y=None):
    sec = lambda q: sum(float(v) * 60 ** i for i, v in enumerate(reversed(q.split('-')))); fs = glob.glob(f'{OUT}/big/*.jpg')
    p = min(fs, key=lambda q: abs(sec(os.path.basename(q)[:-4]) - sec(when.replace(':', '-')))); f = cv2.imread(p); H, W = f.shape[:2]
    if x is None: f = cv2.resize(f, (1120, round(1120 * H / W)), interpolation=cv2.INTER_AREA) if W > 1120 else f
    else: a, b = int(np.clip(x * W - 420, 0, max(0, W - 840))), int(np.clip(y * H - 240, 0, max(0, H - 480))); f = f[b:b + 480, a:a + 840]
    cv2.imwrite(out, f); print(os.path.basename(p), f.shape[1::-1], -(-f.shape[1] // 28) * -(-f.shape[0] // 28), 'tok')

if __name__ == '__main__':
    if sys.argv[1] == 'look': look(sys.argv[2], sys.argv[3], *map(float, sys.argv[4:6]))
    elif sys.argv[1] == 'screen': run(screen(), float(sys.argv[2]))
    else: s = float(sys.argv[3]) if len(sys.argv) > 3 else 0; z = time.time(); run(video(sys.argv[1], s), float(sys.argv[2]), lambda t: f'{s + t - z:.2f}')
