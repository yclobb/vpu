"""Subject SELECTION over time (branch 2). Detection = union of the motion finder's and the salience finder's blobs
(18/21, 11/19 GT hits are among them); this module picks ONE per frame, as a path through time.
General laws only (no game knowledge, no assumed screen axis):
  1. The camera keeps its subject in a stable screen REGION: 2-D revisit density of candidates (both axes measured).
  2. The subject keeps its APPEARANCE: compare each candidate with confident 'seed' picks nearest in time.
  3. The subject moves CONTINUOUSLY: a path that jumps far between frames costs more (Viterbi).
Candidates + descriptors are cached per clip (pickle) so selection rules can be compared without re-streaming."""
import os, pickle, cv2, numpy as np
import subject_motion as SM, subject_salience as SS

CACHE = "C:/Users/liu98/AppData/Local/Temp/claude/s/465715705052/scratchpad/subj_cache"
W_PRIOR, W_APP, W_STR, W_JUMP, NONE_COST = 1.0, 1.5, 0.5, 1.0, 2.5   # fixed, round; not fitted per clip
JUMP_SCALE = 60.0        # px per frame step that costs 1 unit
SEED_MARGIN = 1.5        # top candidate's score / runner-up's to count as a confident seed
K_SEEDS = 5


def _iou(a, b):
    x0, y0 = max(a["x"], b["x"]), max(a["y"], b["y"]); x1 = min(a["x"] + a["w"], b["x"] + b["w"]); y1 = min(a["y"] + a["h"], b["y"] + b["h"])
    inter = max(0, x1 - x0) * max(0, y1 - y0); return inter / max(a["w"] * a["h"] + b["w"] * b["h"] - inter, 1)


def _desc(crop):
    if crop.size == 0: return None
    lab = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    h = cv2.calcHist([hsv], [0, 1], None, [6, 3], [0, 180, 0, 256]).ravel(); h /= max(h.sum(), 1)
    return np.concatenate([lab.mean(0) / 255, lab.std(0) / 128, h, [np.log1p(crop.shape[1]) / 5, np.log1p(crop.shape[0]) / 5]])


def candidates(key, get_frames):
    """Per frame list of dict(x,y,w,h,cx,cy,mot,sal,both,desc). Cached on disk by key."""
    os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, key + ".pkl")
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    mot = SM._blobs(get_frames); sal = SS._frames_blobs(get_frames)
    mmax = max([b["area"] * b["res"] for bl in mot for b in bl] + [1]); smax = max([b["sal"] * b["area"] ** 0.5 for bl in sal for b in bl] + [1])
    per = []
    for bm, bs in zip(mot, sal):
        cs = [dict(x=b["x"], y=b["y"], w=b["w"], h=b["h"], cx=b["cx"], cy=b["cy"], mot=(b["area"] * b["res"] / mmax) ** 0.5, sal=0.0, both=False) for b in bm]
        for b in bs:
            s = (b["sal"] * b["area"] ** 0.5 / smax) ** 0.5
            hit = [c for c in cs if _iou(c, b) > 0.3]
            if hit: hit[0]["sal"] = max(hit[0]["sal"], s); hit[0]["both"] = True
            else: cs.append(dict(x=b["x"], y=b["y"], w=b["w"], h=b["h"], cx=b["cx"], cy=b["cy"], mot=0.0, sal=s, both=False))
        per.append(cs)
    for i, f in enumerate(get_frames()):
        if i >= len(per): break
        for c in per[i]: c["desc"] = _desc(f[c["y"]:c["y"] + c["h"], c["x"]:c["x"] + c["w"]])
    pickle.dump(per, open(p, "wb")); return per


PRIOR = "sep"            # "sep" = product of per-axis revisit densities (region may be a band); "2d" = joint map
NORM = True              # strength of each detector relative to its own median (scales differ between detectors)


def _strength(per):
    mm = np.median([c["mot"] for cs in per for c in cs if c["mot"] > 0] or [1]); sm = np.median([c["sal"] for cs in per for c in cs if c["sal"] > 0] or [1])
    if not NORM: mm = sm = 1.0
    return lambda c: max(c["mot"] / mm, c["sal"] / sm) / (2.0 if NORM else 1.0)


def _prior(per, fw=480, fh=300):
    if PRIOR == "sep":
        hx = np.zeros(fw // 10 + 1); hy = np.zeros(fh // 10 + 1)
        for cs in per:
            for c in cs:
                w = max(c["mot"], c["sal"]); hx[min(int(c["cx"] // 10), len(hx) - 1)] += w; hy[min(int(c["cy"] // 10), len(hy) - 1)] += w
        k = np.ones(5) / 5; hx = np.convolve(hx, k, "same"); hy = np.convolve(hy, k, "same"); hx /= max(hx.max(), 1e-9); hy /= max(hy.max(), 1e-9)
        return lambda c: hx[min(int(c["cx"] // 10), len(hx) - 1)] * hy[min(int(c["cy"] // 10), len(hy) - 1)] ** 0.5
    H = np.zeros((fh // 10 + 1, fw // 10 + 1))
    for cs in per:
        for c in cs: H[min(int(c["cy"] // 10), H.shape[0] - 1), min(int(c["cx"] // 10), H.shape[1] - 1)] += max(c["mot"], c["sal"])
    H = cv2.GaussianBlur(H, (9, 9), 0); H /= max(H.max(), 1e-9)
    return lambda c: H[min(int(c["cy"] // 10), H.shape[0] - 1), min(int(c["cx"] // 10), H.shape[1] - 1)]


def select(per, use_app=True, use_path=True):
    pr = _prior(per); stg = _strength(per)
    base = [[W_PRIOR * pr(c) + W_STR * stg(c) + (0.3 if c["both"] else 0) for c in cs] for cs in per]
    # seeds: frames whose best candidate clearly beats the runner-up
    seeds = []
    for i, (cs, sc) in enumerate(zip(per, base)):
        if not cs: continue
        o = np.argsort(sc)[::-1]
        if (len(o) == 1 or sc[o[0]] > SEED_MARGIN * sc[o[1]]) and cs[o[0]].get("desc") is not None: seeds.append((i, cs[o[0]]["desc"]))
    st = np.array([s[0] for s in seeds]); sd = np.array([s[1] for s in seeds]) if seeds else None
    score = []
    for i, (cs, sc) in enumerate(zip(per, base)):
        row = []
        for c, s in zip(cs, sc):
            if use_app and sd is not None and c.get("desc") is not None:
                near = np.argsort(np.abs(st - i))[:K_SEEDS]; near = near[st[near] != i] if len(near) > 1 else near
                d = np.median(np.linalg.norm(sd[near] - c["desc"], axis=1)); s = s + W_APP * np.exp(-d / 0.25)
            row.append(s)
        score.append(row)
    if not use_path:
        return [cs[int(np.argmax(r))] if cs else None for cs, r in zip(per, score)]
    # Viterbi: states = candidates + 'none'; reward = score, cost = jump distance; 'none' has a flat cost
    n = len(per); back = []; prev_pos = [None]; prev_val = np.array([0.0])
    for i in range(n):
        cs = per[i]; pos = [(c["cx"], c["cy"]) for c in cs] + [None]; val = np.array(score[i] + [-NONE_COST + 0.0])
        cur = np.full(len(pos), -1e18); bk = np.zeros(len(pos), int)
        for j, pj in enumerate(pos):
            for k, pk in enumerate(prev_pos):
                jump = 0.0 if pj is None or pk is None else W_JUMP * np.hypot(pj[0] - pk[0], pj[1] - pk[1]) / JUMP_SCALE
                v = prev_val[k] + val[j] - jump
                if v > cur[j]: cur[j], bk[j] = v, k
        back.append(bk); prev_pos, prev_val = pos, cur
    j = int(np.argmax(prev_val)); path = [None] * n
    for i in range(n - 1, -1, -1):
        path[i] = per[i][j] if j < len(per[i]) else None; j = back[i][j]
    return path


def find_subject(get_frames, key=None, frame_w=480):
    """Drop-in for subject_motion.find_subject: (picks with hue+mask, None)."""
    per = candidates(key, get_frames) if key else _uncached(get_frames)
    path = select(per); picks = [None] * len(path)
    for i, f in enumerate(get_frames()):
        if i >= len(path): break
        b = path[i]
        if b is None: continue
        crop = f[b["y"]:b["y"] + b["h"], b["x"]:b["x"] + b["w"]]
        if crop.size == 0: continue
        g = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        picks[i] = dict(x=b["x"], y=b["y"], w=b["w"], h=b["h"], area=b["w"] * b["h"],
                        hue=int(np.median(cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)[..., 0])), mask=g > max(30, np.percentile(g, 50)))
    return picks, None


def _uncached(get_frames):
    global CACHE
    import tempfile; old = CACHE; CACHE = tempfile.mkdtemp()
    try: return candidates("tmp", get_frames)
    finally: CACHE = old
