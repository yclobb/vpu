# Carlos (fork 2): subject_v2.py, a general subject seed finder (2026-12-10)

## Method (best so far, vl/subject_v2.py). No game knowledge, colours, bands or coordinates.
1. Candidates: union of colour pop-out, compact edge-dense regions and camera-compensated change. Parts are not
   objects: suppress by IoU AND containment (a small box inside a kept box).
2. Overlay law (`still_overlay`), per pixel: has an edge and stays unchanged while the camera moves. It catches
   changing HUD text (counters, %), which `overlay.py` misses, because it only learned the still labels.
   Candidates with more than 30% of their box in the overlay region are dropped.
3. Emission = camera law + pop-out.
   - Camera law (`follow_evidence`): in frames i±3, a followed object reappears at the same screen x, while a world
     object reappears at x + camera shift.
   - Pop-out: Lab distance from the frame's 3 dominant colours. Hue-free, so it also fires for white or black icons.
4. Viterbi over candidates plus a 'none' state. Defaults pop_w=2, none=0.8 (swept on dev only).
5. Input should be >= 30 fps (see findings).

## Results
Dev reference: boxes from `subject_selftrain` (eye-checked 30/30 on 1120). It has errors of its own: on 1113 at
49–51% it sits on decor while v2 is on the player. Correct means the centre is within max(w, h) of the reference.

| clip | finder | correct | wrong | missing |
|---|---|---|---|---|
| 1120 (dev) | seed `player.py`, 10 fps | 94 | 0 | 33 |
| 1120 (dev) | v2, 30 fps | 81 | 33 | 13 |
| 1113 (dev) | seed `player.py`, 10 fps | 101 | 9 | 29 |
| 1113 (dev) | v2, 30 fps | 92 | 29 | 18 |

All dev rows are out of the reference's 127 (1120) / 139 (1113) frames.

Held-out, untuned, coverage and precision by eye on 30 random crops:

| clip | seed `player.py`, 10 fps | v2, 30 fps |
|---|---|---|
| 1206 (20–42 s) | coverage 2% | coverage 33%, ~8/30 crops on the icon (rest: HUD, frame bars, portals) |
| 07-24 (40–62 s) | coverage 34% | coverage 71%, ~10/30 crops on the green icon |

1125 was never opened.

## Verdict
v2 is NOT a drop-in replacement.
- On dev it is less precise than the seed: 29–33 wrong vs 0–9.
- Held-out, it finds the subject sometimes where the seed finds almost nothing, but precision is about 1/3.
  That's too low to seed the self-trainer, since wrong seeds poison it.
- Best use now: a fallback when the seed covers less than about 10% of a clip. Even then, the low precision is the problem.

## Findings (general, worth keeping)
- **Aliasing:** at 10 fps the camera moves ~29 px per frame, about the period of the repeating blocks, so the
  scrolling world looks still and camera-law evidence breaks. At 30 fps the subject wins the evidence in
  58–62% of frames, up from 31–33%. Any motion law in the pipeline needs >= 30 fps frames.
- Greedy chain linking fragments on noisy multi-cue candidates (subject chains of at most 25 frames). Viterbi
  with a 'none' state is the right join. Template-match "follow scores" are useless on flat lines and bars,
  which match anywhere along x.
- Remaining dev errors: mostly the subject's own trail just behind it, plus some spikes. A "the actor leads its
  trail" law would fix the trail cases; not built.

## Open, unverified (blocked by time)
- Suspected cause of 1206's HUD picks: at 30 fps a slow camera moves less than 3 px per frame, so `still_overlay`
  (needs |cam| >= 3) and `follow_evidence` (needs a 12 px shift within ±3 frames) get no evidence. Fix idea:
  pick windows by cumulative camera shift, not frame count. The camera-speed check was still running at hand-off.
  Note: this idea came AFTER seeing the held-out crops, so any re-run with it is no longer untuned.
- The seed-finder baseline at 30 fps on held-out was still running; the table above uses its 10 fps numbers.

## Images
- Crops: carlos_v2_1120.png, carlos_v2_1113.png, carlos_v2_1206.png, carlos_v2_0724.png
- Disagreements with the dev reference (green = reference, red = v2): carlos_wrong_1120.png, carlos_wrong_1113.png
- Overlay masks on dev: carlos_still_1120.png, carlos_still_1113.png
- Probes: carlos_probe_1206.png, carlos_probe_0724.png

Scripts: carlos_eval.py (STEP env), carlos_agree.py, carlos_sweep.py, carlos_gt.py, carlos_dbg.py, carlos_ev*.py.
