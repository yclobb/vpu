"""Lucas 12-11: animate / inanimate RELATIVE TO THE WORLD, not the camera. Inanimate = its screen motion is exactly the
camera's (still in the world: GD's background). Animate = screen motion minus camera motion is non-zero (moves through
the world: GD's player, though it sits still on screen). World velocity = screen flow - camera flow.
Usage: python animate.py CLIPKEY T0"""
import sys, cv2, numpy as np
sys.path.insert(0, "../attention"); import footage

def classify(a, b, dt, thr=40):
    ga, gb = (cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (a, b))
    (cdx, cdy), _ = cv2.phaseCorrelate(np.float32(ga), np.float32(gb))         # camera = dominant shift of the picture
    flow = cv2.calcOpticalFlowFarneback(ga, gb, None, 0.5, 4, 15, 5, 7, 1.5, 0)
    # Lucas: relative to the OBJECTS around it. Objects = textured pixels; the neighbourhood motion is averaged over
    # textured pixels only (flat sky/fill has no motion signal and must not dilute it). Animate = moves unlike its objects.
    t = (cv2.Canny(ga, 60, 150) > 0).astype(np.float32)
    den = cv2.blur(t, (101, 101)) + 1e-6
    near = np.dstack([cv2.blur(flow[..., k] * t, (101, 101)) / den for k in (0, 1)])
    wv = (flow - near) / dt
    tex = cv2.dilate((cv2.Canny(ga, 60, 150) > 0).astype(np.uint8), np.ones((5, 5)))
    anim = ((np.hypot(wv[..., 0], wv[..., 1]) > thr) & (tex > 0)).astype(np.uint8)
    anim = cv2.morphologyEx(anim, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(anim)
    out = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if area < 40: continue
        v = wv[lab == i].mean(0); out.append(dict(x=int(x), y=int(y), w=int(w), h=int(h), vx=float(v[0]), vy=float(-v[1])))
    return (cdx / dt, cdy / dt), out, anim

if __name__ == "__main__":
    key, t0 = sys.argv[1], float(sys.argv[2])
    c = cv2.VideoCapture(footage.CLIPS[key][0]); c.set(cv2.CAP_PROP_POS_MSEC, t0 * 1000)
    fr = [cv2.resize(c.read()[1], (480, 270)) for _ in range(4)]
    cam, sp, anim = classify(fr[0], fr[3], 0.1)
    print(f"# {key} {t0}s camera {-cam[0]:.0f} px/s right (scenery slides {cam[0]:.0f} px/s)")
    print("set layer INANIMATE   # everything whose screen motion is just the camera (still in the world)")
    print("set layer ANIMATE     # moves through the world")
    for s in sorted(sp, key=lambda s: -s['w'] * s['h'])[:8]:
        print(f"    set sprite at ({s['x']},{s['y']}) size {s['w']}x{s['h']}  moves ({s['vx']:.0f}, {s['vy']:.0f}) px/s vs its surroundings")
    vis = fr[0].copy(); vis[anim > 0] = (0.4 * vis[anim > 0] + 0.6 * np.array([0, 0, 255])).astype(np.uint8)
    for s in sp: cv2.rectangle(vis, (s['x'], s['y']), (s['x'] + s['w'], s['y'] + s['h']), (0, 0, 255), 1)
    cv2.imwrite(f"C:/Users/liu98/AppData/Local/Temp/claude/s/465715705052/scratchpad/anim_{key}.png", vis)
