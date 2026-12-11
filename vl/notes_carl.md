# Carl (fork 1): general per-frame detector, `detect_general.frame_to_vl(img)`

No game knowledge, no fixed coordinates (grep for spike/glow/block/orb/player/hud/:66: none).
Laws: background = largest Lab k-means cluster (k=16); regions = connected same-cluster pixels split by Canny edges;
each region -> best of box / ellipse / up-down triangle by mask IoU, thin -> line; a region enclosing holes and
contrasting with the bg = outline: box with stroke + interior fill (linear gradient if top/bottom differ); later
regions inside an outline that match its gradient are dropped (rings drawn first, two passes).

## Results (480x300; dev = 1113/1206/1120 x10 frames; fresh = 07-24, 40-130 s, 10 frames)
| detector | dev fg_iou | dev obj_iou | dev words | 07-24 fg_iou | 07-24 obj_iou | 07-24 words |
|---|---|---|---|---|---|---|
| A transcribe_shapes (GD rules) | 0.701 | 0.513 | 682 | 0.403 | 0.344 | 573 |
| general, first look at 07-24 (clean) | 0.513 | 0.437 | 1284 | 0.286 | 0.244 | 611 |
| general final (+interior-homogeneity) | 0.513 | 0.439 | 1362 | 0.274 | 0.227 | 613 |

Verdict: general loses to A on both sets (-0.07 obj dev, -0.10 obj fresh). Not ready to replace A.
07-24 was viewed once (carl_cmp_0724.png) before the homogeneity rule; that rule was motivated by dev frame r1 too,
and it made 07-24 worse, so the clean row is the honest number.

## Why A wins (checked, not guessed)
- A knows "glow outline around dark gradient" = solid; general rings only fire when the outline closes cleanly;
  Canny splits glows into pieces -> fragments; spikes (~100 px) fall under min_area after edge removal.
- fg_iou rewards drawing bg panels (non-dominant colour): an early hole-fill bug filled whole bboxes and scored
  0.604 dev fg. That was the metric being gamed, not a better detector. obj_iou is the one to trust.
- VL gap (parent's call, vl.py): `line` draws box top-left -> bottom-right and negative sizes are normalised,
  so rising diagonals (07-24 outlines are mostly diagonal) are UNEXPRESSIBLE. Hough lines on dev: +0.007 fg, +36% words.
- Rect-cover of irregular regions, hollow rings, edge-outline boxes: each measured worse; kept as off flags.

## Next (most promising)
1. Let `line` keep direction (signed size, or `line from (x,y) to (x,y)`), then re-test Hough on 07-24-like themes.
2. Group regions by shared outline (glow) BEFORE fitting: a closed contour from the edge map, not from one colour cluster.
3. Score spikes/small items separately (min_area per region is the main miss on dev).
Images: carl_cmp_v1/v2/v3.png (dev), carl_cmp_0724.png (real | general | A), carl_cmp_0724_final.png.
