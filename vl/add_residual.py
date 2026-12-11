"""One general rule for image patches (design doc: "any VL description renders back and can be compared with its
source"): every `every` seconds, render the VL at that moment, compare with the real frame, and attach patches where
the VL is MOST WRONG. Whatever the shapes fail to say (text, faces, icons, effects) gets shown instead.
No knowledge of games, HUDs or subjects. Budget: `k` patches per step, non-overlapping."""
import os, cv2, numpy as np, vl
MAXW, MAXH = 160, 100   # largest patch (screen px at 480x300)
WORLD_DEDUP = True   # same world place + similar look = already shown (B3 12-11)
STRUCTURE = True     # skip edge-poor crops relative to the video (B3 12-11)
SAME_PX = 10         # grey levels (of 255): camera-aligned crops closer than this show the same thing
NOVEL = 0.6   # skip a patch closer than this fraction of the video's median patch-to-nearest distance

def add_residual(prog, frames, times, outdir, stem, every=0.5, k=4, size=48):
    sc = vl.parse(prog); H, W = frames[0].shape[:2]; half = size // 2
    out = [f"# residual patches: where this VL renders most differently from the real frame (top {k} every {every}s)"]
    last = -1e9; seen = []; dists = []                                   # appearance of patches already taken (memory)
    def feat(im):
        # colour make-up only: unchanged when the crop slides over the same object as the camera scrolls (a pixel
        # layout term used to dominate this distance and made every shifted crop of one object look new)
        h = cv2.calcHist([cv2.cvtColor(im, cv2.COLOR_BGR2HSV)], [0, 1], None, [12, 8], [0, 180, 0, 256]).ravel()
        return h / (h.sum() + 1e-6)
    edens = []; shown = []                                                            # (world box, feature) of patches taken
    def aligned_diff(wa, ca, wb_, cb):
        """mean grey difference of two crops over their overlap in WORLD coordinates (camera removed): small = the
        same content at the same place; changed text, a new object or a different frame of an animation = large"""
        ga = cv2.cvtColor(ca, cv2.COLOR_BGR2GRAY).astype(np.float32)
        x0_, y0_ = max(wa[0], wb_[0]), max(wa[1], wb_[1]); x1_, y1_ = min(wa[0] + wa[2], wb_[0] + wb_[2]), min(wa[1] + wa[3], wb_[1] + wb_[3])
        if x1_ - x0_ < 8 or y1_ - y0_ < 8: return 1e9
        ax, ay, bx, by = int(round(x0_ - wa[0])), int(round(y0_ - wa[1])), int(round(x0_ - wb_[0])), int(round(y0_ - wb_[1]))
        w_, h_ = int(x1_ - x0_), int(y1_ - y0_)
        best = 1e9
        for sy in range(-2, 3):          # camera positions are rounded: allow a 2 px misalignment
            for sx in range(-2, 3):
                A_ = ga[max(ay + sy, 0):max(ay + sy, 0) + h_, max(ax + sx, 0):max(ax + sx, 0) + w_]
                B_ = cb[by:by + h_, bx:bx + w_]
                hh, ww = min(A_.shape[0], B_.shape[0]) - 2, min(A_.shape[1], B_.shape[1]) - 2
                if hh >= 8 and ww >= 8: best = min(best, float(np.abs(A_[1:hh, 1:ww] - B_[1:hh, 1:ww]).mean()))
        return best
    def iou(a, b):
        ix = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])); iy = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
        i = ix * iy; return i / (a[2] * a[3] + b[2] * b[3] - i + 1e-6)
    def cam_at(t):   # camera pan at time t, as the VL's own camera lines state it (vl.state_at's rule)
        c = [0.0, 0.0]
        for cm in sc.cameras:
            e = vl.ease_fn(sc, cm.ease)(min(max((t - cm.at) / max(cm.duration or 0.5, 1e-9), 0.0), 1.0))
            for st in cm.steps:
                if st.action == "pan": c[0] += st.args[0] * e; c[1] += st.args[1] * e
        return c
    for f, t in zip(frames, times):
        if t - last < every: continue
        if cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).std() < 4: continue     # blank = dropped frame, nothing to see
        last = t
        r = np.array(vl.render(sc, (W, H), t=t).convert("RGB"))[:, :, ::-1].astype(np.float32)
        err = cv2.GaussianBlur(np.abs(r - f.astype(np.float32)).mean(2), (0, 0), size / 4)
        n = 0
        for _try in range(4 * k):
            if n >= k: break
            y, x = np.unravel_index(np.argmax(err), err.shape)
            if err[y, x] < 8: break
            # the patch covers the whole connected region the VL got wrong around the peak (a crop that cuts an
            # object or a line of text in half loses its meaning), between size and MAXW x MAXH
            reg = (err > 0.5 * err[y, x]).astype(np.uint8)
            _, lab = cv2.connectedComponents(reg); ys_, xs_ = np.nonzero(lab == lab[y, x])
            bx0, bx1 = max(0, xs_.min() - 4), min(W, xs_.max() + 5); by0, by1 = max(0, ys_.min() - 4), min(H, ys_.max() + 5)
            bw, bh = min(max(bx1 - bx0, size), MAXW), min(max(by1 - by0, size), MAXH)
            x0 = int(np.clip((bx0 + bx1) // 2 - bw // 2, 0, W - bw)); y0 = int(np.clip((by0 + by1) // 2 - bh // 2, 0, H - bh))
            crop = f[y0:y0 + bh, x0:x0 + bw]
            ed = float((cv2.Canny(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY), 60, 140) > 0).mean())
            # structure: a crop with far fewer edges than this video's typical patch (smooth sky, plain fill) shows a
            # colour, not a thing; colours are already in the shapes. Relative to the video, no fixed constant.
            if STRUCTURE and len(edens) >= 10 and ed < 0.3 * np.median(edens):
                err[max(0, y0 - half):y0 + bh + half, max(0, x0 - half):x0 + bw + half] = 0; continue
            edens.append(ed)
            fv = feat(crop); cx, cy = cam_at(t); wb = (x0 - cx, y0 - cy, bw, bh)   # world box
            if seen:
                d = min(np.abs(fv - q).sum() for q in seen[-60:])
                # the same place in the world, looking the same as when shown = already shown
                # (skipped unless it changed far more than patches typically differ: then something happened there)
                same_place = WORLD_DEDUP and any(iou(wb, w2) > 0.3 and aligned_diff(wb, crop, w2, c2) < SAME_PX
                                 for w2, q2, c2 in shown[-60:])
                # novelty relative to THIS video: much closer than typical = already shown (no fixed constant)
                if same_place or (len(dists) >= 10 and d < NOVEL * np.median(dists)):
                    err[max(0, y0 - half):y0 + bh + half, max(0, x0 - half):x0 + bw + half] = 0; continue
                dists.append(d)
            seen.append(fv); shown.append((wb, fv, cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY).astype(np.float32)))
            fn = f"{stem}_res_{t:05.2f}_{n}.png"
            cv2.imwrite(os.path.join(outdir, fn), cv2.resize(f[y0:y0 + bh, x0:x0 + bw], (bw * 2, bh * 2), interpolation=cv2.INTER_NEAREST))
            out.append(f"# patch {t:.2f}s screen ({x0}, {y0}) {bw}x{bh} error {err[y, x]:.0f}: {fn}")
            n += 1
            err[max(0, y0 - half):y0 + bh + half, max(0, x0 - half):x0 + bw + half] = 0
    return prog + "\n" + "\n".join(out)
