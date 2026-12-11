import cv2, numpy as np, sys, importlib; sys.path.insert(0, "../attention"); import footage
mod = importlib.import_module(sys.argv[1]); tag = sys.argv[2]; STEP = float(__import__("os").environ.get("STEP", "0.1"))
for key, t0, t1 in [tuple(a.split(":")) for a in sys.argv[3:]]:
    t0, t1 = float(t0), float(t1)
    cap = cv2.VideoCapture(footage.CLIPS[key][0]); fps = cap.get(5); fr = []
    for t in np.arange(t0, t1, STEP):
        cap.set(1, round(t * fps)); ok, f = cap.read(); fr.append(cv2.resize(f, (480, 300), interpolation=cv2.INTER_AREA))
    r = mod.find_subject(fr); per = r[0] if isinstance(r, tuple) else r
    idx = [i for i, b in enumerate(per) if b is not None]
    rng = np.random.default_rng(1); pick = sorted(rng.choice(idx, min(30, len(idx)), replace=False)) if idx else []
    crops = []
    for i in pick:
        b = per[i]; cx, cy = int(b["x"] + b["w"] / 2), int(b["y"] + b["h"] / 2)
        c = cv2.copyMakeBorder(fr[i], 40, 40, 40, 40, cv2.BORDER_CONSTANT)[cy:cy + 80, cx:cx + 80]
        c = cv2.resize(c, (80, 80)); cv2.rectangle(c, (40 - b["w"] // 2, 40 - b["h"] // 2), (40 + b["w"] // 2, 40 + b["h"] // 2), (0, 0, 255), 1); crops.append(c)
    while len(crops) % 10 or not crops: crops.append(np.zeros((80, 80, 3), np.uint8))
    cv2.imwrite(f"carlos_{tag}_{key}.png", np.vstack([np.hstack(crops[i:i + 10]) for i in range(0, len(crops), 10)]))
    print(tag, key, f"coverage {len(idx)}/{len(fr)} = {len(idx)/len(fr):.0%}", flush=True)
