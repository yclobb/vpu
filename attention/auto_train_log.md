
## Auto-training run 2026-12-10 12:36  (selection: leave-one-LEVEL-out MRAI X3 <-> Riptide/Circacles at B=16; keep if gain > 2 SE)
R0 R0 region hint (baseline): CV recall 0.353  (315s)
  final test on the 07-24 level (never used to choose): recall 0.177 / 0.317 / 0.511 at B=8/16/32; greedy with the same prior 0.162 / 0.281 / 0.444; searcher lead +1.5+-0.2 / +3.6+-0.4 / +6.7+-0.6 pts
  constants: C=0.0 ell=0.7 decay=0.5 N0=1.0 plan_depth=1
R1 per-cell blurry hint: CV recall 0.488 vs champion 0.353: +13.5 +- 0.6 pts -> KEEP  (873s)
  final test on the 07-24 level (never used to choose): recall 0.255 / 0.447 / 0.681 at B=8/16/32; greedy with the same prior 0.251 / 0.438 / 0.666; searcher lead +0.3+-0.2 / +0.8+-0.3 / +1.5+-0.5 pts
  constants: C=0.1 ell=0.7 decay=0.5 N0=1.0 plan_depth=1
R2 learned prior (logistic on low-res + past frame + position): CV recall 0.473 vs champion 0.488: -1.5 +- 0.3 pts -> reject  (1472s)

## Round 4 2026-12-10 13:07: champion prior = cell

## Round 5 2026-12-10 13:08: surprise-weighted look budget (alpha), event-weighted recall
  CV (held-out level, both ways): alpha 0.0: 0.387 (+0.0+-0.0); alpha 0.5: 0.394 (+0.6+-0.3); alpha 1.0: 0.391 (+0.4+-0.5); alpha 1.5: 0.384 (-0.3+-0.8); alpha 2.0: 0.372 (-1.6+-1.1)
R5 best alpha 0.5: KEEP  (4s)
  final test 07-24, alpha 0.0: searcher 0.408, greedy 0.400 (event-weighted, mean 16 looks/frame)
  final test 07-24, alpha 0.5: searcher 0.397, greedy 0.387 (event-weighted, mean 16 looks/frame)
  NOTE: R5 passed at exactly 2 SE but lost on the untouched test (0.397 vs 0.408): treated as REJECTED (borderline win that did not transfer).
    fold hold-out mrai: mix=0.0 C=0.1 ell=0.7 decay=0.5
    fold hold-out riptide: mix=0.0 C=0.1 ell=0.7 decay=0.0

## Round 6 2026-12-10 13:12: coarse-to-fine menu (regions first), B=16. Prediction before running: loses to flat.
  flat menu: 0.489
  coarse-to-fine, open parts at reward >= 0.05: 0.355  (-13.4 +- 0.6 pts vs flat)
  coarse-to-fine, open parts at reward >= 0.1: 0.355  (-13.4 +- 0.6 pts vs flat)
  coarse-to-fine, open parts at reward >= 0.2: 0.344  (-14.4 +- 0.7 pts vs flat)
  coarse-to-fine, open parts at reward >= 0.35: 0.250  (-23.9 +- 1.3 pts vs flat)
R6 done (15s)
R3 finer grid + head-start strength N0: CV recall 0.494 vs 0.488: +0.6 +- 0.3 pts -> KEEP  (2677s)
    fold hold-out mrai: mix=0.5 C=0.1 ell=0.7 decay=0.5
    fold hold-out riptide: mix=0.5 C=0.03 ell=0.7 decay=0.5
R4 camera-carried memory (cell prior): CV recall 0.503 vs 0.488: +1.6 +- 0.4 pts -> KEEP  (1494s)
  final test on the 07-24 level (never used to choose): recall 0.257 / 0.452 / 0.690 at B=8/16/32; greedy with the same prior 0.251 / 0.438 / 0.666; searcher lead +0.5+-0.1 / +1.3+-0.3 / +2.4+-0.4 pts
  constants: C=0.02 ell=0.85 decay=0.3 N0=2.0 plan_depth=1
Champion after this run: R3 finer grid + head-start strength N0  (3608s total)
  final test on the 07-24 level: recall 0.258 / 0.458 / 0.702 at B=8/16/32; lead over greedy +0.7+-0.2 / +1.9+-0.3 / +3.6+-0.5 pts
  constants: mix=1.0 C=0.1 ell=0.7 decay=0.5
