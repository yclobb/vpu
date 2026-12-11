# VPU attention searcher (M4)

Merged KR-UCT + SS-MCTS from the VPU design doc (rev 41, "Foveation"):
https://claude.ai/artifact/FstmPCGz6SbfTiy7Hqd7jJ

- `vpu_attention/searcher.py`: the searcher. Kernel sharing of values and visit counts, N0 head start,
  flags `use_depth_pressure` and `use_z_salience` (both off), coarse-to-fine menu over the part-whole tree,
  progressive widening, B looks per frame, stats kept between frames, optional MCTS lookahead (`plan_depth`).
- `vpu_attention/toy.py`: the doc's toy world rebuilt from its description (12x12 pieces, 16 regions, 2 moving
  blobs, isolated events, noisy region hint) plus greedy and random baselines.
- `tests/test_searcher.py`: formulas checked against hand-computed values (12 tests; a wrong kernel or a dropped
  head start fails 3-4 of them).
- `bench.py`: tune per searcher on training seeds, score on 30 fresh seeds at B = 8, 16, 32.

## Use

```python
s = AttentionSearcher(items, Config())       # items: Item(id, pos, parent, scale, children)
s.focus({"ball": 2.0})                       # task relevance from Claude, sticky
s.begin_frame(priors, budget=B)              # priors: periphery surprise + label entropy per item
while (a := s.next_look()) is not None:
    reward = look(a)                         # uncertainty drop x relevance - cost
    s.report(a, reward, uncertain=...)       # surprised/uncertain -> its parts join the menu
```

## Choices the doc leaves open (mine, tunable)
- Widening ranks a node's candidates by Q~ (the head-start-informed shared value).
- Stats persist across frames, multiplied by `stat_decay` each frame.
- Plans have no rollouts: a simulated look is a virtual visit worth its expected value Q~; each edge backs up the
  mean expected reward per look of the rest of its plan.

Run tests: `python -c "import sys;sys.path.insert(0,'tests');import test_searcher as t;[getattr(t,n)() for n in dir(t) if n.startswith('test_')]"`
Run bench: `python bench.py`

## Results on the rebuilt toy (2026-12-10, bench_out2.txt)
Tuned at B=16 on 12 training seeds, scored on 30 fresh seeds. Paired difference vs KR-UCT on the same seeds,
points of recall (B=8 / 16 / 32):
- sharing off: -1.3 / -3.2 / -6.0 (+-0.5): sharing is the real gain, as in the doc
- plain UCT: -1.5 / -3.9 / -7.6; greedy: -2.1 / -4.0 / -7.8; random: -22 / -38 / -52
- depth pressure at plan_depth 1: -0.4 / +0.3 / +0.3 (+-0.2). CAUTION: at depth 1 gamma cancels (gamma^0 = 1), so
  this row tests only the b/B budget factor (-2 SE at B=8, 1.5 SE elsewhere). With plan_depth 3, gamma tunes to 0.0
  (a hard floor) and the paired change vs plain lookahead is +0.0 / -0.0 / -0.2 (+-0.2-0.3): no effect. Keep off.
- z salience: -0.1 / +0.1 / -0.1: nothing, keep off (tuned lam 0.03, near zero, as in the doc)
- MCTS lookahead (plan_depth 3): -0.1 / +0.6 / +0.2 (+-0.4 / 0.2 / 0.3): 3 SE at B=16 only, <1 SE elsewhere
- Edge check: KR-UCT C 0.03, ell 0.5, decay 0.5 all interior. Plain UCT tunes to C 0 and decay 0 (hard floors).
KR-UCT absolute recall 0.274 / 0.485 / 0.742; random 0.058 / 0.106 / 0.224 (doc: 0.056 / 0.109 / 0.222).
Tuned constants in this toy: C 0.03, ell 0.5, stat_decay 0.5 (Config defaults still follow the doc: C 0.3).
Real footage (M4) decides; the toy only checks the code reproduces the doc's ordering.

## Real footage (2026-12-10, footage.py + bench_footage.py, bench_footage_out.txt)
Stand-in perception: 24x15 grid cells; event = full-res change not explained by the camera scroll (top 10%,
threshold from train clips); hint = same change on a 1/8-size frame per 3x3-cell region. HUD masked, glitch frames skipped.
Event maps checked by overlay on real frames (they land on the player, orbs, portals, saws, particles).
Tuned on 3 recordings (Circacles, MRAI X3 x2), tested on Riptide 120 (26 episodes of 2 s).
CORRECTION (Lucas): Riptide 120 IS Circacles (later version), so this was NOT a held-out level; the numbers below
are optimistic. Superseded by auto_train.py: leave-one-level-out + the 07-24 level as untouched final test.
Held-out recall at 8 / 16 / 32 looks: KR-UCT 0.191 / 0.325 / 0.508; greedy 0.160 / 0.267 / 0.425;
sharing off 0.160 / 0.276 / 0.432; doc-default constants 0.144 / 0.247 / 0.407; random 0.023 / 0.050 / 0.095.
All KR-UCT leads are >= 5 SE (paired). Tuned: C 0.01, ell 0.7, stat_decay 0.5 (all inside the grid).

## Auto-training (auto_train.py, log in auto_train_log.md) - honest split
Selection: train on one level, score the other (MRAI X3 <-> Riptide/Circacles), keep a change only if > 2 SE.
Final test: 07-24 level (dark grey, 140 s), never used to choose. Camera/flash frames (>40% of cells) not scored.
- R0 baseline (region hint): final 0.177 / 0.317 / 0.511 at B=8/16/32; lead over greedy +1.5 / +3.6 / +6.7 pts.
- R1 per-cell blurry hint: CV +13.5 +- 0.6 pts KEEP; final 0.255 / 0.447 / 0.681; lead over greedy shrinks to
  +0.3 / +0.8 / +1.5: once the periphery is sharp, it does most of the work.
- R2 learned logistic prior: CV -1.5 +- 0.3, reject.
- Perfect-knowledge ceiling on the test level: 0.288 / 0.533 / 0.860 (R1 reaches ~84% of it at B=16).
- Periphery resolution (training levels, B=16, greedy / searcher): 1/4 0.477 / 0.533; 1/8 0.444 / 0.489;
  1/16 0.329 / 0.400. 1/8 is the knee; the searcher matters most when the periphery is poor (+7 pts at 1/16).
- Speed: kernel cached + siblings vectorised: identical results, ~1/3 faster per episode.
- R5 surprise-weighted look budget: CV alpha 0.5 +0.6 +- 0.3 (exactly 2 SE) but worse on the untouched test
  (0.397 vs 0.408): treated as rejected. With many rounds, 2 SE is a loose bar: borderline wins need to transfer.
- Robustness: event definition top 20% / 10% / 5% of cell change keeps the same ordering (per-cell > region hint,
  searcher > greedy), searcher edge smallest at top 5% (the periphery alone catches the biggest changes).
- Falsification: greedy + last-frame memory does NOT match the searcher (-4 to -10 pts): the edge is within-frame
  sharing (a hit pulls looks to its neighbours), not memory.
- Why the test-level edge is small (+0.8 vs +3-7 on training levels): not clustering (similar on all levels,
  P(neighbour is event | event) 0.40-0.51) but headroom: greedy already reaches 82% of the ceiling on 07-24
  (59-67% elsewhere). The searcher adds most where the periphery is weakest (MRAI X3: +6-7 pts).
- Pixel budget (~15.4k px/frame, a look = one 20x20 full-res cell = 400 px), training levels:
  1/4 preview + 16 looks 0.533; 1/8 preview + 33 looks 0.692; 1/16 preview + 38 looks 0.643.
  Spend pixels on looks, keep the periphery at 1/8 (+15.9 +- 0.6 pts vs the sharper preview). Pixels only:
  per-look overhead (latency, calls) is not modelled.
- Budget check (CV): C=0.1 best or tied at B=8, 16 and 32 (C=1.0 collapses: 0.215 / 0.400); no per-budget tuning needed.
- R6 coarse-to-fine menu (regions first; ASSUMPTION: a region look costs 1 look, finds nothing, reward = share of
  event cells, opens its 9 cells above a threshold): -13 to -24 pts vs the flat menu at B=16, as predicted before
  running. At 360 cells the flat menu wins; coarse-to-fine only pays if the menu is far larger than the budget.
- Fine-grid check (fine_grid_test.py, 1440 pieces of 10 px, MRAI X3): coarse-to-fine still loses (-4.2 +- 0.8 at
  B=16, -17.2 at B=64), but the loss shrinks as pieces/budget grows (360/16: -13; 1440/16: -4). Trend consistent
  with "pays only for very large menus"; not shown to ever win.
- R7 anisotropic kernel (share further sideways / less): round is best (x-scale 0.5: -0.6, 0.75: -0.1, 1.5: -1.1 +- 0.2). Reject.
- Frame-rate check (20 fps extraction, footage20_*.npz, CV both ways, fixed C 0.1 ell 0.7): camera-carried memory
  helps at 20 fps (mix 0.5 or 1, decay 0.5: +1.2 +- 0.2 pts). It ALSO helps at 10 fps: R4 CV +1.6 +- 0.4 KEEP.
  (Earlier note "folds pick mix 0 at 10 fps" was my misreading: those lines were the mix-0-only baseline pass.)
- 20 fps camera memory CONFIRMED on untouched 07-24: +0.3/+1.0/+2.3 +- 0.1 at B=8/16/32.
- Transcriber v0 (vl/transcribe.py, colour blobs -> box lines): 82% pixels within 30/255 but that is mostly background; spikes/text/outlined blocks become mush; ~1150 VL words/frame (too many). Needs object-level shapes (poly spikes, outline boxes, text) + tracking across frames to emit anims instead of per-frame boxes.
- R3 (finer grid, N0=2, C 0.02, ell 0.85, decay 0.3) HOLDS on 07-24: 0.257/0.452/0.690 vs R1 0.255/0.447/0.681; lead over greedy +0.5/+1.3/+2.4 (was +0.3/+0.8/+1.5). Champion = R3 + camera-carried memory (R4).
- Edge check: R3's C=0.02 sat on the fine grid's top edge; C 0.05 / 0.1 give +0.10+-0.08 / -0.02+-0.13: flat, edge is harmless.
- R3 vs R1 paired on 07-24 (68 episodes): +0.18+-0.11 (B=8, 1.7 SE, tie) / +0.49+-0.09 (B=16, 5 SE) / +0.91+-0.17 (B=32, 5 SE). Real but small; edge check deliberately on training only (choosing on 07-24 would spend the test).
- Haiku sweeps vs R3 champion (CV, B=16, sweep.py): neighbour_radius 1.5-6 identical (flat menu: every cell is a
  sibling, siblings always share, so the cut-off never acts; matters only with hierarchy). N0 2 is the peak
  (0.5: -3.0, 1: -0.7, 3: -0.2 tie, 4: -0.6). stat_decay 0.15/0.45: tie. Ablations: no sharing -4.5 +- 0.6,
  no head start (plain UCT) -36.2 +- 1.5. Champion stands.
- plan_depth 2/3 on footage: -0.07/-0.08 +- 0.05 (tie): lookahead buys nothing, as in the toy. MCTS sweep exhausted; champion stands.
- END-TO-END (belief_test.py: transcriber input = carried picture refreshed only where the looker looks).
  First result "random/oldest beat the searcher" was TEST-SPECIFIC: the test's hint was raw frame difference
  without camera compensation (the camera's own scroll lit everything). Stale rule and blurry start were cleared by
  ablation (ranking unchanged). With the right hint, prediction error = |carried picture - preview| (the doc's
  surprise), B=32: 1120 greedy 0.551 / searcher 0.478 vs oldest 0.501; 1113 searcher 0.663 / greedy 0.636 vs 0.579
  (pixel error 11.6-15.2 vs 15.4-18.8). B=16 mixed (1120: oldest 0.440 best). Design: aim looks at prediction
  error, not change; coverage still matters at small budgets (new screen enters ~22 cells/frame).
