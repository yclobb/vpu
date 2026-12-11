# Instance A: per-frame transcriber (vl/transcribe_shapes.py)

frame_to_vl(img) -> VL text. Semantic layers, drawn in order:
1. background: dominant colour + panels (objects inpainted away; visibly off-background areas as rectangles,
   median colour) + thin parts as line segments (SVD fit, split until straight; axis-aligned ones as thin boxes,
   diagonals as `line` with negative height for "/").
2. solids: dark pixels + anything a white glow outline ENCLOSES (GD blocks are dark->blue gradients). Shapes via a
   cover that keeps a piece as a triangle (`poly`, `state down`) if IoU >= 0.75 with a true triangle mask, else
   splits at the emptiest row/col into boxes. Padded 2 px, white stroke, adjacent same-size boxes merged.
   Dark parts touching the frame edge with no glow ring (vignette, ground shading) become background regions.
3. items: saturated, off-hue pixels -> circle (ellipse) or box. 4. white text/lines: thin -> segments, else text box.
No renderer changes needed (vl.py untouched; negative-size lines already work).

## Scores (40 eval frames; 07-24 = 10 held-out frames, looked at only after tuning)
| version | fg_iou | fg_err | words |
|---|---|---|---|
| v0 blobs (baseline) | 0.405 | 34.5 | 1193 |
| quadtree (generic compression) | 0.55-0.81 | 12-20 | 6800-20600 |
| v1 k-means parts + rect split | 0.505 | 20.2 | 2362 |
| v4 glow-enclosed solids | 0.516 | 31.5 | 708 |
| v6 interior mask + pad (spikes appear) | 0.555 | 27.9 | 846 |
| v7 lines + off-bg panels | 0.707 | 23.6 | 996 |
| final (min_len 20, merges, shading rule) | **0.698** | **23.9** | **672** |
| 07-24 held-out: v0 / final | 0.395 / **0.447** | 65.4 / 77.0 | 1327 / **600** |

Helped: semantic layers instead of colour clusters; "enclosed by glow" for blocks; triangle test at every split;
segments for thin lines (+0.15 IoU, the largest step); dropping short segments (-230 words, -0.005 IoU).
Didn't: bg k=2/4 (k=3 best), stroke off (same IoU, worse colour), relative dark threshold (broke 07-24 blocks:
0.447 -> 0.407, reverted), band-width rule alone (vignette isn't one part).

## Caveats / failure modes
- fg_iou counts background panels and grid lines as foreground (about half of it): drawing background earns
  score. My objects-only IoU (dark solids | saturated items | white) is 0.51; its "extra" is mostly the lower half
  of blocks, because the renderer has no gradient fill (vl.py texture gradient isn't drawn). A_cmp_objdiff.png
- 07-24 (dark theme): blocks are found, spikes mostly missed (black interior on a near-black background), portals
  and characters become big colour boxes (fg_err 77). A_cmp_0724.png
- Text has no OCR (none installed): "Attempt 1" is a blended text box. Follow-up: OCR -> `says`. A_cmp_final.png
- Still ~670 words/frame: per-frame description repeats static scenery; the big saving is instance B's tracking
  (emit once + camera pan). 234 ms/frame.
- Objects only GD-tested; thresholds (glow S<170 V>215, dark V<100) are GD-specific.

## Round 2 (coordinator: gradients, dark-theme spikes, <= 700 words)
frame_to_vl = v2; frame_to_vl_v1 reproduces round 1 exactly. Object metric: evaluate_objects.score_objects
(dark solids far from bg | saturated off-hue items | white; panels/grid lines excluded).
| version | set | fg_iou | fg_err | words | obj_iou | obj missed / extra |
|---|---|---|---|---|---|---|
| v1 | eval40 | 0.698 | 23.9 | 672 | 0.510 | 0.16 / 0.75 |
| v1 | 07-24 | 0.447 | 77.0 | 600 | 0.333 | 0.48 / 0.55 |
| v2 | eval40 | 0.694 | 23.2 | 674 | 0.525 | 0.20 / 0.63 |
| v2 | 07-24 | 0.483 | 73.2 | 698 | 0.385 | 0.33 / 0.73 |
Changes: blocks get `texture gradient linear 90 TOP BOTTOM` (measured medians of top/bottom quarter, glow
excluded) when the fade is >= 60; glow = low saturation and (V > 215 or V > bg V + 100), so dark-theme outlines
(150-210 after downscaling) close and spikes are found; dark pixels near a dark background aren't solids.
Words held under 700 by min_len 40 and gradients only on strong fades (gradient costs +2 words per block).
Tried: stroke width 1 (drops "2"): 07-24 obj_iou 0.353, worse. min_area 50: fewer words, -0.005 obj_iou.
Remaining: 07-24 extra 0.73 = items (portals/characters) as big colour boxes; dark-theme black sawblades missed.
Images: A_cmp_r2_final2_0724.png, A_cmp_r2_final2_eval40.png.
