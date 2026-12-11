"""Transcriber v0: frame -> VL. Quantise colours (k-means, 8), connected blobs >= MIN px become `box` shapes
(bounding box, mean colour). Measured by re-rendering the VL and comparing to the frame."""
import sys, cv2, numpy as np, vl
MIN = 40
def frame_to_vl(img, k=8):
    small = img.reshape(-1, 3).astype(np.float32)
    _, lab, cen = cv2.kmeans(small, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0), 2, cv2.KMEANS_PP_CENTERS)
    lab = lab.reshape(img.shape[:2]); lines = []
    bg = np.bincount(lab.ravel()).argmax()
    for c in range(k):
        if c == bg: continue
        n, cc, st, _ = cv2.connectedComponentsWithStats((lab == c).astype(np.uint8))
        for i in range(1, n):
            x, y, w, h, a = st[i]
            if a < MIN: continue
            b, g, r = cen[c].astype(int)
            lines.append((a, f"box s{len(lines)} at ({x}, {y}) size {w}x{h} fill #{r:02X}{g:02X}{b:02X}"))
    lines.sort(key=lambda t: -t[0])                      # big first, small drawn on top
    b, g, r = cen[bg].astype(int)
    return [f"box bg at (0, 0) size {img.shape[1]}x{img.shape[0]} fill #{r:02X}{g:02X}{b:02X}"] + [l for _, l in lines]
if __name__ == "__main__":
    path, t0, n = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
    cap = cv2.VideoCapture(path); fps = cap.get(5); errs = []; toks = []
    for i in range(n):
        cap.set(1, round((t0 + i * 2) * fps)); ok, f = cap.read()
        f = cv2.resize(f, (480, 300), interpolation=cv2.INTER_AREA)
        code = "\n".join(frame_to_vl(f)); toks.append(len(code.split()))
        img = np.array(vl.render(vl.parse(code), (480, 300)).convert("RGB"))[:, :, ::-1]
        e = np.abs(img.astype(int) - f.astype(int)).mean(2)
        errs.append(((e < 30).mean(), e.mean()))
        if i == 0: cv2.imwrite("transcribe_cmp.png", np.vstack([f, img])); open("transcribe_sample.vl", "w").write(code)
    errs = np.array(errs)
    print(f"{n} frames: pixels within 30/255 of the real frame {errs[:,0].mean():.0%}, mean error {errs[:,1].mean():.1f}/255, VL words/frame {np.mean(toks):.0f}")
