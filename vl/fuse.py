"""Fused tracker (12-11): OpenCV VitTrack = fast lock (any object, ~5 ms/frame) + Lucas's multi-target rule:
follow every look-alike of the target; one that stays fixed to the WORLD for ~0.3 s while the view pans is background
(a sign/picture). If VitTrack sits on background, or loses confidence, re-lock it on the moving look-alike nearest
to where the player should be by now (last trusted position + motion)."""
import numpy as np, cv2
from lock import _mask
from multilock import peaks

MODEL = 'C:/Users/liu98/Documents/vpu/models/vittrack/object_tracking_vittrack_2023sep.onnx'

def _vit(f, x, y, wh):
    p = cv2.TrackerVit_Params(); p.net = MODEL; t = cv2.TrackerVit_create(p)
    t.init(f, (int(x - wh[0] / 2), int(y - wh[1] / 2), int(wh[0]), int(wh[1]))); return t

def animate_blobs(prev, f, dcam, amin=30, amax=4000):
    """Lucas's animate rule: shift the previous frame by the camera move, then whatever still changed moved in the world."""
    M = np.float32([[1, 0, dcam[0]], [0, 1, dcam[1]]])
    p = cv2.warpAffine(cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY), M, (f.shape[1], f.shape[0]), borderMode=cv2.BORDER_REPLICATE)
    d = cv2.absdiff(p, cv2.cvtColor(f, cv2.COLOR_BGR2GRAY))
    m = cv2.dilate((d > 30).astype(np.uint8), np.ones((5, 5), np.uint8))
    n, _, st, cen = cv2.connectedComponentsWithStats(m)
    return [tuple(cen[k]) for k in range(1, n) if amin <= st[k, 4] <= amax]

def fuse_track(frames, seed_xy, cam, fps=30.0, size=32, thr=0.6, gate=25, glance_s=0.3, low=0.3,
               self_bg=False, anim_relock=False, box=None, dyn=False, upd_int=200, upd_thr=0.5, itu_int=100, itu_thr=0.55):
    """dyn: STARK-style dynamic template (Yan et al. ICCV 2021: refresh every upd_int frames if score >= upd_thr;
    SkiTB 2025 incremental update: any frame with score > itu_thr if >= itu_int frames since the last). Published
    defaults, not tuned here. The look-alike check uses the CURRENT template, so it follows the player's current look."""
    # box = (w, h) of the target at the start, from the caller: nothing here assumes a target size. q scales every
    # distance that used to be a pixel count tuned on 32 px icons.
    wh = tuple(box) if box else (size, size); size = max(16, 2 * int(round((wh[0] * wh[1]) ** 0.5 / 2)))
    size = min(size, 2 * (min(frames[0].shape[:2]) // 2) - 2); q = size / 32; gate *= q
    h = size // 2; x, y = map(int, seed_xy); G = max(3, int(round(glance_s * fps)))
    _H, _W = frames[0].shape[:2]; x, y = int(np.clip(x, h, _W - h)), int(np.clip(y, h, _H - h))   # crop must fit
    orig = frames[0][y - h:y + h, x - h:x + h]; om = _mask(orig)
    vit = _vit(frames[0], seed_xy[0], seed_xy[1], wh)
    cands = []                      # look-alike tracks: dict(pts=[(i,x,y)], miss, bg)
    trust = dict(i=0, x=x, y=y, vx=0.0, vy=0.0); out = [(x, y)]; events = []
    last_upd = 0
    selfw = []                      # VitTrack's own world positions (is the lock itself on background?)
    prev = frames[0]
    off = 0                         # frames the lock has NOT been on any look-alike (multi-lock's good part)
    for i in range(1, len(frames)):
        f = frames[i]
        ok, b = vit.update(f); sv = vit.getTrackingScore() if ok else 0.0
        lost = not ok or b[2] <= 0              # VitTrack reports (0, 0) when lost: that is not a position
        vx_, vy_ = out[-1] if lost else (b[0] + b[2] / 2, b[1] + b[3] / 2)
        # --- Lucas's multi-target layer: follow every look-alike, judge background by world motion
        ps = peaks(f, orig, om, thr, h=h); used = set()
        for c in cands:
            _, px, py = c['pts'][-1]
            best = min(((k, np.hypot(cx - px, cy - py)) for k, (cx, cy, s) in enumerate(ps) if k not in used),
                       key=lambda t: t[1], default=None)
            if best is None or best[1] > gate: c['miss'] += 1; continue
            used.add(best[0]); c['pts'].append((i, ps[best[0]][0], ps[best[0]][1])); c['miss'] = 0
            if len(c['pts']) > G:
                (ia, ax, ay), (ib, bx, by) = c['pts'][-G - 1], c['pts'][-1]
                pan = np.hypot(cam[ib][0] - cam[ia][0], cam[ib][1] - cam[ia][1])
                wmove = np.hypot((bx - cam[ib][0]) - (ax - cam[ia][0]), (by - cam[ib][1]) - (ay - cam[ia][1]))
                c['bg'] = pan > 6 and wmove < max(3, 0.1 * pan)   # moves WITH the background, to 10% (camera estimate error)
        for k, (cx, cy, s) in enumerate(ps):
            if k not in used: cands.append(dict(pts=[(i, cx, cy)], miss=0, bg=False))
        cands = [c for c in cands if c['miss'] <= 3]
        live = [c for c in cands if c['miss'] == 0]
        on = min(live, key=lambda c: np.hypot(c['pts'][-1][1] - vx_, c['pts'][-1][2] - vy_), default=None)
        on_bg = on is not None and on['bg'] and np.hypot(on['pts'][-1][1] - vx_, on['pts'][-1][2] - vy_) < 12 * q
        if lost: selfw = []
        selfw.append((vx_ - cam[i][0], vy_ - cam[i][1], cam[i][0], cam[i][1])); selfw = selfw[-(G + 1):]
        if self_bg and len(selfw) > G:
            pan_s = np.hypot(selfw[-1][2] - selfw[0][2], selfw[-1][3] - selfw[0][3])
            if pan_s > 6 and np.hypot(selfw[-1][0] - selfw[0][0], selfw[-1][1] - selfw[0][1]) < max(3, 0.1 * pan_s):
                on_bg = True; selfw = []            # the lock itself is stuck to the level: a glance, not the player
        anim = [] if not anim_relock else animate_blobs(prev, f, (cam[i][0] - cam[i - 1][0], cam[i][1] - cam[i - 1][1])); prev = f
        near = on is not None and np.hypot(on['pts'][-1][1] - vx_, on['pts'][-1][2] - vy_) < 15 * q
        off = 0 if near else off + 1
        off_target = off >= G           # following something that doesn't look like the target for ~0.3 s
        if on_bg or off_target or sv < low:       # glance over: back to the moving look-alike where the player should be
            k = i - trust['i']; ex, ey = trust['x'] + trust['vx'] * k, trust['y'] + trust['vy'] * k
            ok_c = [c for c in live if not c['bg']] + ([dict(pts=[(i, ax, ay)], bg=False) for ax, ay in anim] if anim_relock else [])
            if k > G: ok_c = ok_c                       # lost a while: any moving look-alike on screen
            else: ok_c = [c for c in ok_c if np.hypot(c['pts'][-1][1] - ex, c['pts'][-1][2] - ey) < 80 * q]
            if ok_c:
                c = min(ok_c, key=lambda c: np.hypot(c['pts'][-1][1] - ex, c['pts'][-1][2] - ey))
                vx_, vy_ = c['pts'][-1][1:]; vit = _vit(f, vx_, vy_, wh)
                events.append((i, 'relock-bg' if on_bg else 'relock-off' if off_target else 'relock-low')); off = 0
        since = i - last_upd
        if dyn and not on_bg and ((since >= upd_int and sv >= upd_thr) or (since >= itu_int and sv > itu_thr)):
            c_ = f[int(vy_) - h:int(vy_) + h, int(vx_) - h:int(vx_) + h]
            if c_.shape[:2] == (size, size):
                orig, om = c_.copy(), _mask(c_); vit = _vit(f, vx_, vy_, wh); last_upd = i
        if not on_bg and near and sv >= low:
            dt = i - trust['i']
            trust.update(i=i, vx=(vx_ - trust['x']) / dt, vy=(vy_ - trust['y']) / dt, x=vx_, y=vy_)
        out.append((vx_, vy_))
    return np.array(out, float), events
