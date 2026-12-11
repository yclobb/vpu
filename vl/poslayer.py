"""Lucas 12-11: VL doesn't decide 'player' vs 'HUD'. It reports a POS-INANIMATE layer = sprites whose POSITION stays
fixed on screen while the camera scrolls, and marks each sprite animate (its look keeps changing) or inanimate.
Usage: python poslayer.py CLIPKEY T0 SECONDS"""
import sys, cv2, numpy as np
sys.path.insert(0, "../attention"); import footage

def pos_layer(frames, fps, occ_thr=0.7, min_area=60):
    g = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]
    moving, occ, shifts = 0, np.zeros(g[0].shape, np.float32), []
    for k, (a, b) in enumerate(zip(g, g[1:])):
        (dx, dy), r = cv2.phaseCorrelate(np.float32(a), np.float32(b))
        if np.hypot(dx, dy) < 1.0: continue                                 # count only frames where the world scrolls
        moving += 1; shifts.append((k, dx, dy))
        occ += cv2.dilate((cv2.Canny(b, 60, 150) > 0).astype(np.uint8), np.ones((9, 9), np.uint8))   # something is THERE
    if moving < 5: return [], moving
    m = ((occ / moving) > occ_thr).astype(np.uint8)                         # occupied in most scrolling frames = fixed position
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    out = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if area < min_area or w * h > 0.25 * m.size: continue
        # aperture check: a FIXED sprite matches its own spot better unshifted than shifted by the camera's motion;
        # a line/edge sliding along itself matches both equally -> it belongs to the scrolling world, not this layer
        stay = mvd = 0.0
        for k, dx, dy in shifts:
            A = g[k].astype(np.float32); B = g[k + 1].astype(np.float32)
            M = np.float32([[1, 0, dx], [0, 1, dy]]); As = cv2.warpAffine(A, M, (A.shape[1], A.shape[0]))
            stay += np.abs(B[y:y + h, x:x + w] - A[y:y + h, x:x + w]).mean()
            mvd += np.abs(B[y:y + h, x:x + w] - As[y:y + h, x:x + w]).mean()
        if stay >= 0.8 * mvd: continue
        crops = [gg[y:y + h, x:x + w].astype(np.float32) for gg in g[::2]]
        change = np.mean([np.abs(p - q).mean() for p, q in zip(crops, crops[1:])])   # how much its look changes
        out.append(dict(x=int(x), y=int(y), w=int(w), h=int(h), change=float(change), animate=change > 6))
    return out, moving

if __name__ == "__main__":
    key, t0, secs = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    c = cv2.VideoCapture(footage.CLIPS[key][0]); c.set(cv2.CAP_PROP_POS_MSEC, t0 * 1000)
    fr = [cv2.resize(c.read()[1], (480, 270)) for _ in range(int(secs * 10)) for _ in range(3)][::3]
    sp, mv = pos_layer(fr, 10)
    print(f"set layer POS_INANIMATE:   # fixed screen position while the world scrolls ({mv} scrolling frames)")
    for s in sorted(sp, key=lambda s: (s['y'], s['x'])):
        print(f"    set sprite {'animate  ' if s['animate'] else 'inanimate'} at ({s['x']},{s['y']}) size {s['w']}x{s['h']}   # look change {s['change']:.1f}")
    vis = fr[len(fr) // 2].copy()
    for s in sp: cv2.rectangle(vis, (s['x'], s['y']), (s['x'] + s['w'], s['y'] + s['h']), (0, 0, 255) if s['animate'] else (255, 255, 0), 2)
    cv2.imwrite(f"C:/Users/liu98/AppData/Local/Temp/claude/s/465715705052/scratchpad/pos_{key}.png", vis)
