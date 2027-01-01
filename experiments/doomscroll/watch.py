"""VPU's live eyes and ears on my own browser tab, through the bridge (cdp.mjs): never the screen, speakers or microphone.
python watch.py OUT   POST /new = forget everything, start a new Short; POST /notes = notes so far + OUT/now.png"""
import sys, os, time, threading, json, base64
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, 'C:/Users/liu98/Documents/vpu-public/vpu')
import numpy as np, cv2
import see, live_see, live_hear
from lib import ask
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
KEEP_TOP = .78                          # the bottom of a Short carries its title and channel: never captured

S = {}; lock = threading.Lock()
def new(): 
    with lock: S.update(t0=time.time(), box=None, F=[], tiles=[], ev=[], snd=[], ear=live_hear.Ear(), last=0, heard=0., loud=0., frames=0, n=S.get('n', 0) + 1)
new()

def box():
    """where the video is on the page, 0-1; the caption area of a Short is left out"""
    v = json.loads(ask('/', "(()=>{let v=window.__main&&__main();if(!v)return '[]';let r=v.getBoundingClientRect();return JSON.stringify([r.x/innerWidth,r.y/innerHeight,r.right/innerWidth,(r.y+r.height*(location.href.includes('/shorts/')?" + str(KEEP_TOP) + ":1))/innerHeight])})()") or '[]')
    return [min(1, max(0, q)) for q in v] or None

def eyes():
    at = 0
    while True:
        a = time.time()
        if S['box'] is None or a - at > 2: S['box'], at = box(), a
        d = ask('/frame')
        if d and S['box']:
            f = cv2.imdecode(np.frombuffer(base64.b64decode(d['jpg']), np.uint8), 1); h, w = f.shape[:2]; x0, y0, x1, y1 = S['box']
            f = f[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]; t = time.time()
            if f.size:
                S['frames'] = d['n']; wide = f.shape[1] > f.shape[0]
                with lock:
                    S['F'].append((t, cv2.resize(f, (see.W, see.H), interpolation=cv2.INTER_AREA)))
                    while S['F'][0][0] < t - live_see.REMEMBER: S['F'].pop(0)
                    if not S['tiles'] or t - S['tiles'][-1][0] >= .95: S['tiles'].append((t, live_see.tile(f, (240, 135) if wide else (150, 208)))); S['tiles'] = S['tiles'][-32:]
        time.sleep(max(0, 1 / live_see.LOOKS - (time.time() - a)))

def events():
    while True:
        time.sleep(.15)
        with lock: seen, n, last, t0 = list(S['F']), S['n'], S['last'], S['t0']
        if len(seen) < 10: continue
        T = np.array([t for t, _ in seen]); fps = (len(T) - 1) / (T[-1] - T[0])
        for e in see.events(T, np.stack([f for _, f in seen]), fps):
            if max(last + .15, T[0] + live_see.BEFORE) < e['t'] <= T[-1] - live_see.AFTER:
                last = e['t']
                with lock:
                    if S['n'] == n: S['ev'].append(f"{e['t'] - t0:.1f} {see.words(e)}"); S['last'] = last

def ears():
    while True:
        time.sleep(1); x = np.frombuffer(base64.b64decode(ask('/sound') or ''), np.int16).astype(np.float32) / 32768
        if not len(x): continue
        S['heard'] += len(x) / 22050; S['loud'] = float(np.abs(x).max())
        x = live_hear.resample(x, 22050); n, ear, t0 = S['n'], S['ear'], S['t0']; now = time.time()
        for line in ear.feed(x, now):
            t, w = live_hear.when(line, now)
            if S['n'] == n: S['snd'].append(f'{max(0, t - t0):.0f} {w}')

def guard(f):
    def run():
        while True:
            try: f()
            except Exception as e: print(f.__name__, repr(e), flush=True); time.sleep(1)
    return run
for f in (eyes, events, ears): threading.Thread(target=guard(f), daemon=True).start()

class Q(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        if self.path == '/new': new()
        with lock: d = dict(n=S['n'], seen=round(time.time() - S['t0'], 1), heard=round(S['heard'], 1), loud=round(S['loud'], 2), frames=S['frames'], ev=S['ev'][-30:], snd=S['snd'][-24:]); tiles = list(S['tiles']); t0 = S['t0']
        if self.path == '/notes' and tiles:
            k = min(16, len(tiles)); pick = [tiles[round(i * (len(tiles) - 1) / max(1, k - 1))] for i in range(k)]; P = []; tiles = [q for q in pick if q[1].shape == pick[-1][1].shape]; C = 5 if tiles[-1][1].shape[1] > 200 else 8
            for t, p in tiles: p = p.copy(); live_see.stamp(p, f'{t - t0:.0f}s'); P.append(p)
            while len(P) % C: P.append(np.zeros_like(P[0]))
            cv2.imwrite(OUT + '/now.png', np.vstack([np.hstack(P[i:i + C]) for i in range(0, len(P), C)]))
        b = json.dumps(d).encode(); self.send_response(200); self.end_headers(); self.wfile.write(b)
print('ready', flush=True); HTTPServer(('127.0.0.1', 9414), Q).serve_forever()
