"""Shared transcriber score (do not edit without telling the coordinator).
score(frames, vl_codes): frames = list of BGR 480x300 uint8, vl_codes = list of VL text (one per frame, or a single
animated program with times; pass times= to render at t).
Foreground = pixels far (>40/255 max channel) from the frame's dominant colour (the background), HUD excluded.
 - fg_iou: IoU of foreground masks, real vs rendered (does the VL put things where things are?)
 - fg_err: mean abs colour error on the real foreground only (0-255)
 - words: VL words per frame (cost; lower is better at equal accuracy)
Eval set: frames_eval() = 40 frames: 10 from each of 1113, 1206, 1120, 1125, every 2 s from clip start + 1 s."""
import sys, cv2, numpy as np
sys.path.insert(0, "../attention")
import footage, vl
HUD = np.zeros((300, 480), bool); HUD[:66, :135] = True; HUD[:16, :] = True

def frames_eval(keys=("1113", "1206", "1120", "1125"), n=10):
    out = []
    for k in keys:
        path, t0, t1 = footage.CLIPS[k][:3]; cap = cv2.VideoCapture(path); fps = cap.get(5)
        for i in range(n):
            cap.set(1, round((t0 + 1 + 2 * i) * fps)); ok, f = cap.read()
            if ok: out.append(cv2.resize(f, (480, 300), interpolation=cv2.INTER_AREA))
    return out

def fg_mask(img):
    q = (img // 16).reshape(-1, 3); vals, cnt = np.unique(q, axis=0, return_counts=True)
    bg = vals[cnt.argmax()] * 16 + 8
    m = np.abs(img.astype(int) - bg).max(2) > 40; m[HUD] = False
    return m

def score(frames, codes, times=None, size=(480, 300)):
    ious, errs, words = [], [], []
    for i, f in enumerate(frames):
        code = codes[i] if times is None else codes
        sc = vl.parse(code); t = 0.0 if times is None else times[i]
        r = np.array(vl.render(sc, size, t=t).convert("RGB"))[:, :, ::-1]
        a, b = fg_mask(f), fg_mask(r)
        ious.append(vl.iou(a, b))
        errs.append(np.abs(r.astype(int) - f.astype(int)).mean(2)[a].mean() if a.any() else 0)
        words.append(len(code.split()) if times is None else len(code.split()) / len(frames))
    return dict(fg_iou=float(np.mean(ious)), fg_err=float(np.mean(errs)), words=float(np.mean(words)))

if __name__ == "__main__":
    import transcribe
    fr = frames_eval(); print("v0 blobs:", score(fr, ["\n".join(transcribe.frame_to_vl(f)) for f in fr]))
