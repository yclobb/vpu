# Instance B: transcriber, time side (track.py)

Goal: one animated VL program per clip (camera + world objects declared once + anims), instead of a box list per
frame. Scored by evaluate.score(frames, program, times) on 10 s windows of 1120 (from 6 s) and 1113 (from 7 s), 10 fps,
GOOD frames only (glitch frames excluded, see below). Baseline = v0 per-frame blobs on the same frames.

## Versions (fg_iou / fg_err / VL words per second of video)
| version | 1120 | 1113 |
|---|---|---|
| v0 per-frame blobs (baseline) | 0.427 / 36.2 / 10737 | 0.336 / 41.7 / 13592 |
| v1 track, camera on raw phase corr | 0.333 / 40.9 / 7310 (all frames) | 0.289 / 36.8 / 9246 |
| v2 + glitch mask, robust camera, cuts, fixed palette, in-view fades | 0.375 / 36.0 / 4534 | 0.312 / 34.6 / 6642 |
| v3 + camera Douglas-Peucker, net-motion test, merge static | 0.403 / 35.8 / 3134 | 0.355 / 34.6 / 4362 |
| v4 (vl fixes applied) fades on, min life 2 | 0.427 / 34.1 / 3134 | 0.347 / 34.1 / 3690 |
| **v4 default: fades on, min life 3** | **0.458 / 34.0 / 1883** | 0.298 / 34.4 / 2562 |
| v4 fades off, min life 3 | 0.444 / 34.6 / 1100 | 0.297 / 34.2 / 1492 |

NOTE: v1-v3 numbers were scored with the opacity bug (opacity/fades invisible), so they are not comparable to v4.
Min life is clip-dependent (1120 best at 3, 1113 at 2): short tracks on 1113 are real small objects, on 1120 flicker.

## What helped (in order of size)
1. Fixed per-clip colour palette (k-means once, not per frame): blobs keep colour -> tracks survive.
2. Capture-glitch frames: ~4-9% of frames show ONLY the background layer (no play layer, no HUD; B_cmp_lowr_frames.png
   right column). footage.py's std<8 filter misses them (background has texture). Detected by bright-pixel count
   < 0.6 x local median. Unhandled, they inject junk camera shifts (e.g. dx +84 px) and everything drifts.
3. Camera: phase correlation between GOOD frames; weak match (r<0.3) = steady scroll unless content jumps (cut).
   Piecewise-linear fit within 4 px: ~4 camera lines per second instead of 10.
4. Motion = net displacement > 12 px (blob jitter faked motion: 796 -> 67 moving tracks on 1120).
5. Scenery fades: with opacity actually rendered they DO help (+1.4 IoU on 1120) at +70% words; kept on.

## vl.py bugs / gaps found
- BUG (fixed by patch in vl_ext_B.py, vl.py untouched): state_at applies not-yet-started steps at e=0; `fade out`
  at e=0 sets opacity 1, so `opacity 0` + `anim at 1s {fade in}` + `anim at 2s {fade out}` is visible before 1 s.
  Fix: skip steps with local <= 0. Repro: python vl_ext_B.py.
- BUG 2 (patched in vl_ext_B.py): render ignores opacity entirely: ImageDraw(img, "RGBA") on an RGBA canvas writes
  pixels without blending and convert("RGB") drops alpha, so `opacity 0` draws fully opaque and every fade is
  invisible. Fix: draw on an RGB canvas (PIL blends there). Verified: opacity 0 -> background, 0.5 -> (127,0,0).
  This affects ANY VL user of render (instance A, evaluate.py), so it should go into vl.py itself.
- GAP: `cut` parses but render/state_at ignore it; I encode cuts as an instant camera pan to a world segment 4000 px
  below. GAP: camera moves every shape (no screen-fixed layer for HUD, no parallax from `depth`).
- PERF: render ~1 s/frame with ~1500 shapes (state_at rebuilds ease functions per step per call).

## Failure modes (images)
- B_cmp_v1_1120.png: v1 clutter (camera drift from glitch frames).
- B_cmp_v3_1120.png: camera right (blocks land in place) but background tiles (a separate palette colour) become
  hundreds of boxes, and blobs are boxes, not spikes/outlines: the detector (instance A) limits fg_iou now.

## For the coordinator
- Glitch frames also exist in the attention footage; footage.py's std<8 check misses them. They likely fall under the
  >40%-cells "camera" filter there, but worth confirming. evaluate.frames_eval() can also pick glitch frames.
