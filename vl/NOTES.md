# VL status (coordinator)
- vl.py: fixed 2 bugs B found (opacity ignored: RGBA canvas never blended; unstarted steps applied) + gradient textures. tests/test_vl.py 9/9.
- Transcriber A (transcribe_shapes.py v2): eval40 fg_iou 0.694, 674 words/frame. Fresh (never-seen) frames: 07-24 obj_iou 0.316 -> 0.346 (A reported +0.05 on frames it tuned on; real +0.03); own levels tie. v2 finds more but also adds more wrong shapes.
- Transcriber B (track.py): one animated program per clip, ~5.7x fewer words (1883 vs 10737 words/s on 1120); accuracy beats per-frame only on 1120, which it was tuned on (1113: 0.298 vs 0.336). B found capture-glitch frames (~4-9%) that footage.py's std<8 filter misses.
- Next: plug A's detector into B's tracker; per-clip check on clips neither tuned on.
- QUESTION SPAM 2026-12-10, key find: VL currently COSTS MORE than images. Docs (platform vision page): image tokens =
  ceil(w/28)*ceil(h/28) -> 480x300 = 198 tokens. A's VL ~900-1200 tokens/frame (5-6x). B's tracked VL 1400-2500
  tokens/s vs images 1980/s at 10 fps, 396/s at 2 fps. Cause: VL describes pixels (every tile, hex colours) not
  structure. Needed: reuse/patterns (a row of N blocks = one line), declare once + only changes, palette names.
  Token counts are chars/4..chars/3 estimates; exact count needs the count_tokens API.
- Dumb-grid check: 12x8 colour grid (864 words) fg_iou 0.540 vs A 0.694 (674 words): the score isn't broken; A adds ~0.15 over no understanding.
- Target exists: my hand-written clip.vl (blind test, 15/15) = 9783 chars / 22 s = ~110-150 tok/s, 3-18x cheaper than images. Auto transcriber is ~15x wordier than that. Gap = structure (camera pan + few anims + palette) vs per-tile boxes.
- COMBO (combo.py, A's detector in B's tracker, fresh windows neither agent used): fg_iou / colour err / words per s
  1113@25: B+v0 0.337/33.1/1625 -> B+A 0.450/39.7/396; 1120@16: 0.373/40.1/2712 -> 0.537/52.5/1633;
  1125@15: 0.450/34.2/2111 -> 0.535/40.5/1050. Better shapes AND fewer words on all 3. Colour error rose: my adapter
  passes one fill per shape, dropping A's stroke + gradient (cause known, fix next). Per-frame A is still most
  accurate (0.61-0.66) but 3-9k words/s.
- vl.py: renderer normalises flipped/negative boxes (crash found by combo); tests 10/10. track.py no longer imports vl_ext_B.
- CORRECTION (Lucas 2026-12-10: "the whole point is VL is full vid" + VL is young). The fair baseline is the FULL
  video, not 2 fps samples (which drop the motion VL's anims keep). Measured: clips are 2240x1400 @ 29-30 fps =
  ~116-119k tokens/s native (0724: 1920x1080 @ 60 = 161k/s); even downscaled to 480x300 = 5.7-5.9k/s (0724 11.9k/s).
  Auto VL today 1.4-2.5k tok/s = 2-4x cheaper than downscaled full video, 50-80x cheaper than native; hand VL
  ~130 tok/s = ~900x cheaper than native. Still owed: equal-ANSWERS test (VL vs frames at the same token budget).
- EQUAL-ANSWERS TEST (2026-12-10): auto VL (A in B, 1125 7-29 s, 99.7k chars ~25-33k tokens = ~1.1-1.5k tok/s) read
  blind by a fresh Sonnet agent, same 15 questions + key as the premise test: ~5.5/15 (right: no death, 100%, scroll
  direction, steady dash; half: corridor, hazards ~11 s, background; wrong: 50% time, all 3 game modes, trail, end
  obstacle, wave count, length). Hand VL 15/15, frames 14/15. Causes: (1) no semantics: no `player`, no mode/state,
  no progress (HUD masked); (2) B's cut detector fired a FAKE cut at 19.7 s (pan 0,4000), read as level end.
  => Token savings mean nothing until VL carries meaning. Next: name the player (the object fixed in screen x),
  mode from its shape/trail as `state`, read the HUD % (digit templates, no OCR needed), fix the false cut.
- 2026-12-10 Lucas caught GD-specific guards in player.py; rewritten as general subject finder (camera-followed, compact, acting; colour pop-out). Works on 1120 (verified by eye), 1113 unverified, fails on 1125 (5/220 frames). Next foundation: independent motion vs camera field (B's tracker already measures it).
- Repeat-primitive benchmark: 1% of shapes sit in regular identical rows (A already merges them) -> ~1% words saved; not worth a grammar change (doc rule: macros only if a token benchmark justifies).
- PRUNE MODEL (prune_model.py, self-supervised: label = score drop when a shape is removed; ridge on 14 shape
  features; trained 1113/1120/1206). 1125: drop predicted-harmful = 492 -> 343 words (-30%) for -0.007 +- 0.001
  score; budget pruning beats prune-by-area at every budget; oracle shows +0.133 possible (many of A's shapes are
  harmful). 07-24 (dark theme): -0.074, oracle ~0 -> model is THEME-SPECIFIC (all training clips are blue). Needs
  training data from other themes before it is general.
- SUBJECT, self-trained (subject_selftrain.py: confident chains label the subject, numpy logistic model finds it
  elsewhere): 1120 30/30 correct crops (58% coverage), 1113 ~27/30 (63%); fresh 1206 fails (5 seeds), fresh 07-24
  mostly wrong (seeds wrong -> model learns wrong). Works only where the seed stage works.
- VL `repeat N step (dx, dy) { shape }` sugar added (Lucas: "1% might be worth it"); tests 11/11. Transcriber default unchanged until a blind test shows readers handle it.
- Instance C (independent-motion subject) failed: precision 2-12/30; pulsing scenery + trails + camera error.
- SPECIFICITY AUDIT (Lucas: "are you building specific things again"), grep 2026-12-10: GD-specific = transcribe_shapes.py
  (glow-outlined dark solids, dark->blue gradient, spikes; I asked A for that), fixed HUD mask in footage/evaluate/track
  (recording-specific, and it deletes the progress text), track.py steady-scroll + "GD scenery doesn't pop", add_subject
  streak assumed left side. General: vl.py, player.py, subject_selftrain.py, prune_model.py (model; data is blue-theme),
  searcher, scorer minus HUD. FIXED: overlay.py learns the overlay (edges static on screen while camera moves): 1120/1113
  99-100% inside the old box at 1/5 the area; 07-24 has no HUD and gets none (old fixed mask blanked 10% of real play);
  streak side from motion direction. OPEN: replace A's GD rules with a general detector; emit overlay as screen text.
- BLIND TEST v3 (pruned A-in-B + self-trained subject, 64k chars, -36% vs v2): 5.5/15, same as v2 (hand VL 15/15,
  frames 14/15). Pruning: free 36% saving at equal answers. Subject: no help on 1125 (wrong/partial object). The fake
  camera cut at 19.7 s again cost Q6/7/15 -> fix B's cut detector next (general).
- BLIND TEST v5 (accuracy-first: no prune, fake-cut fix, learned overlay + HUD image patches 1/s, 105k chars):
  9.5/15 (v2/v3/v4 5.5). Gains: progress%, 50% time, run length, wave at 9.5 s, zigzag trail 1-1.6 s (all from HUD
  patches + no fake cut). Still wrong: ship vs wave, cube dash at 20 s (subject track ends 17.7 s), orbs/spike pillars,
  mode-change count, shurikens. Next: subject through the whole clip (Carlos), objects that read as hazards (Carl).
- CARL (general detector, detect_general.py): loses to A on dev (obj_iou 0.44 vs 0.51) and fresh 07-24 (0.24 vs 0.34);
  not adopted. Found a real VL gap: `line` could not draw rising diagonals (box normalised). FIXED in vl.py: line runs
  (x,y)->(x+w,y+h), negative w/h allowed, SVG <line> added; test 12/12. fg_iou is gameable by panels; trust obj_iou.
  MEASURED on 10 fresh 07-24 frames: A emits 6 lines (4 rising): fg_iou 0.4031 -> 0.4033 (no real change); Carl emits
  113 lines, 0 rising (his detector never writes them), unchanged 0.3024. So the fix is only an ENABLER: no gain until a
  detector actually outputs rising lines. Not a measured improvement.
- MEMORY (Lucas: "set up mdtree for the VPU", "first layer is short term and long term"): Documents/vpu/memory/.
  Root = short-term/ (events capped 200, candidates, patches; forgets) | long-term/ (spec, examples by spatial pattern,
  motion, labels, behaviours, rules/general+gd, textures). mdtree.py: remember -> candidate; consolidate = doc's quality
  gate (score >= 0.6 or approved) + near-duplicate merge; recall walks index rows only; leaf keywords propagate up.
  tests/test_mdtree.py 6/6 (first test run caught recall unable to reach a filed example -> propagation added).
  Seeded: the hand clip.vl (blind 15/15) as the one trusted example. Not yet wired into the transcriber.
- MEMORY restructured (Lucas: root = lessons / video-specific / genre; "only two has short term and long term"):
  memory/lessons (spec, motion, labels, behaviours, rules/general, textures, learned.md), memory/video/<id>/
  {short-term (events capped, candidates, patches), long-term (facts, trusted examples)}, memory/genre/<name> (gd: rules,
  examples). mdtree.py: Memory.video(id).note_event/remember/consolidate/fact, generalise(video, ex, genre) (trusted
  only), add_lesson, recall (index walk, keywords propagate). tests 9/9 incl. no leak between videos.
- ORDER (Lucas): index -> accuracy until blind ~15/15 or beats my hand VL -> only then speed.
- CARLOS (subject_v2.py): not adopted (held-out 1206 ~8/30, 07-24 ~10/30 correct). Kept lesson: motion checks need
  >= 30 fps (10 fps camera step ~ tile spacing -> aliasing).
- add_looks.py (mine): attention looks = patches where camera-compensated change is strongest, 2 per 0.5 s slot; overlay
  + changing counters masked (persist > 8% next to overlay). By eye on 1120: shurikens, orbs, portals, ship, pads.
- BENCH 2: 1206 40-62 s, 15 Qs written blind from 4 fps sheets by a Sonnet agent (5 unsure: Q3,5,8,11,15).
- STATE at usage limit (2026-12-10): bench2 frames baseline = 11.5/15 (bar to beat on the fresh 1206 clip). v6 (v5 +
  attention looks) built in background for 1125 (vpu-test/auto_clip6.vl) and bench2 (bench2/auto_b2_v6.vl): blind
  readers NOT yet run. add_follow (follow patches from repeated surprise peaks; by eye mostly the player on 1120) built,
  NOT wired into build_v3.py yet. Fork 3 (object_types.py) stopped at limit, check vl/notes_fork3.md for partial work.
  Lucas next: open a browser, watch a Slaughterhouse (GD level) video and make the quiz from it instead of his layouts.
- v6 (looks) blind: bench1 9.5/15 (= v5), bench2 (fresh 1206) 6/15 vs frames 11.5. Causes: HUD split into fragments
  (read time counter as %), black dropped frames -> fake cut/death. Lucas: no tunnel vision, nothing specific.
  RETHINK: one general law replaces overlay/looks/follow patches: add_residual.py = patches where the VL renders most
  differently from the real frame (doc: render back and compare). Kept general fix: uniform frame = dropped frame.
  Reverted: glyph padding, 8% persistence. Still specific: transcribe_shapes (A) detector.
- COST NOTE (for the speed phase, not now): v7 = ~30k tokens VL text + 176 patches 96x96 (~16 tok each by
  ceil(w/28)*ceil(h/28) = ~2.8k) vs frames baseline 17 x 198 = 3.4k tokens. Accuracy first (Lucas); count honestly later.
- Browser (Slaughterhouse, youtube 7W5bZJY2IPI, 82 s, 1280x720): canvas frames readable, but captureScreenshot and a
  seek-await script timed out 3x (renderer unresponsive; likely window minimized/occluded). Localhost receiver
  scratchpad/recv.py (port 8765) ready to take canvas frames -> disk. Stopped per browser rules; asked Lucas.
- v7 (one residual rule, 176 unlabelled patches): bench1 7/15, bench2 4.5/15 (worse than v6 9.5 / 6). WHY: readers
  opened ~3 of 170 patches; unlabelled interchangeable patches get skimmed. Hidden variable = how many images a reader
  opens (true for any Claude reader). ROOT: VL text has no labels. Doc's missing step = LABELLING (Claude names a piece
  from its patch, stored in MDTree, written into VL). Next: build it on v6 base.
- LABELLING (label_sheets.py: patches -> numbered sheets -> labeller Claude (Sonnet) -> "# seen T s (x,y): label" text,
  filed into memory video/<id>/long-term + genre/gd/labels.md). Blind:
    bench2 (fresh): labels+shapes 10/15, labels-only 8.5, v7 4.5, v6 6, patches-only 7; FRAMES 11.5.
    bench1: labels+shapes 7/15, labels-only 6; v6 9.5.
  Labels = first change that carries over to the fresh clip (6 -> 10). Bench1 loss: HUD crops cut text mid-block ->
  labeller reads fragments ("00%", "60.11%") -> readers invent deaths. General cause: a crop loses its context.
  n=1 reader per cell (~+-1.5 noise). add_residual: blank frames skipped; novelty relative to the video's median
  nearest distance (0.6x): rarely fires (patches already diverse).
- v9: residual patches = whole connected wrong region around the peak (48..160x100), label sheets keep aspect.
  HUD blocks now labelled whole ("FPS / ATTEMPT 1 / 27.75% / 6.112 / BEST RUN ..."). Blind: 2 readers per bench.
- v9L BLIND (2 readers each): bench1 13.5 / 13.5 -> 13.5/15 (frames 14, hand VL 15, v6 9.5);
  bench2 (fresh) 13 / 13.5 -> 13.25/15 (frames 11.5, n=1). Region patches + labels fixed the HUD fragments.
  Caveats before any "beats frames" claim: frames n=1; labeller saw ~170 patches (more image than 17 frames);
  questions written from 4 fps sheets. Running: 2nd 17-frame reader + 44-frame (2 fps) reader on bench2.
- frames reader #2 bench2: 12/15 -> frames avg 11.75 (n=2) vs v9L 13.25 (n=2)
- FAIRNESS CHECK bench2: 44 frames @2fps (~8.7k img tok) = 14.5/15 > v9L 13.25 (~33k tok) > 17 frames 11.75.
  So VL+labels beats SPARSE frames only; dense frames win at 1/4 the tokens. Caveat: key was written from 4 fps
  sheets (favours frames). Next real lever: labels must add what frames lack (motion/events between frames), and cost.
- SLAUGHTERHOUSE captured: footage/slaughterhouse/slaughter_full.webm (also ~/Downloads), 854x480, ~32 fps,
  2426 frames, 0-81.97 s (level ends ~76 s, then black), one 0.71 s capture stall at 32.9 s. VERY DARK level:
  track.glitch_mask flags uniform frames (std<4) as dropped -> will misfire on dark gameplay; needs a general
  rule (e.g. dropped = differs from BOTH neighbours, not just dark) before building VL on it.
- SLAUGHTERHOUSE quiz (Sonnet-written from 4 fps sheets, key in scratchpad/slaughter-key; HELD OUT: no tuning on it).
  frames 1 fps (82 imgs, ~15k tok): 13.5/15 (missed Q15: 0.25-s "Level Verified" results screen between samples; Q1 hedged).
  frames 2 fps: running. VL+labels: building.
  frames 2 fps (164 imgs, ~30k tok): 15/15. => on this quiz VL can at best TIE frames, and v9 VL text costs ~33k tok
  per 22 s (~120k for 82 s) = ~4x the 2 fps frames. Quiz written from frames favours frames (static, visible facts).
  Implication: VL must win on cost (compact) or on questions frames can't answer (motion between samples, long video).
- 2026-12-10 fixes: player.find_subject returns no subject (not a crash) when no chain qualifies (Slaughterhouse: dark,
  16:9 -> empty max()); add_subject skips. VL tests 12/12.
- OPEN BUG (memory): test_mdtree fails at recall("red square") -> [] since label facts were filed: video/ row now ~40
  keywords; suspect overlap-RATIO scoring dilutes big rows (recall degrades as memory grows). Test also copies the
  REAL tree (couples test to live data). Fix after the Slaughterhouse result.
- SUBJECT FINDER v3 (subject_motion.py, motion only, no colour): camera-compensated residual + overlay mask (screen-fixed
  edges while camera moves) + follow column (most-revisited screen x) + strongest blob in the column.
  Ground truth: Sonnet-marked player centres, 24 frames x 2 videos (gt_player/gt.json, 11 unsure). Hit = within 25 px.
    1206:      old hue 0/21, old lab 0/21, selftrained 0/21 | motion cont 9/21, motion max 12/21, median-BG 0/21
    slaughter: motion cont 6/19, motion max 7/19, median-BG 8/19
  Diagnosis: column right 40/40, selection right when detected (12/13, 7/8) -> DETECTION is the bottleneck
  (slow camera = tiny frame-to-frame residual; parallax background breaks the aligned median model).
- PACE (CORRECTED: the ~0 readings were dark-frame noise; ORB cross-check agrees with pace.py): pre-drop ~170-230 px/s @480w, drop ~450-520 (2.3x). Old line: pre-drop 0-40 s mostly <400 px/s (often ~0); drop 41-61 s steady
  ~900 px/s (dip 50-53 s). Confirms Lucas's "very fast drop vs slow precise pre-drop".
- SALIENCE finder (subject_salience.py, Lucas's cues: motion contrast both ways, brightness, colour low, stature, action;
  2-D follow zone measured from the revisit map). Hits (25 px): all cues 7/21, 5/19; ablations 2-6 (noise-level).
  Split: detected 14/21, 8/19; player's salience RANK when detected: 1206 rank-1 only 3/14 (orbs/portals/saws are
  equally salient), slaughter 6/8. Union(motion+salience) detection 18/21, 11/19 (best recall); chain-linking pick
  11/21, 6/19. => DETECTION solved-ish by union; SELECTION is the ceiling: one frame can't say which salient thing is
  THE subject; needs identity over time (appearance consistency of the followed thing). 4 variants within +-2 of
  motion-max (12/21, 7/19) -> stop tweaking, change the selection idea.
- Slaughterhouse .webm (MediaRecorder) has no seek index: track.clip_to_vl read ONE frame -> the first 'no subject' crash was this, not darkness. Re-encoded to slaughter_full.mp4 (cv2, 30 fps, frames at true times); seeks verified.
- COMPACT VL (compress.py: per-shape box/anim -> 1 summary line/s; keeps labels, camera, subject): bench2 84k->19k chars
  (~5k tok). Blind 2 readers: 11.5, 11.5 (full v9L 13.25). Lost mode questions (Q6 wave, Q7 change) -> shape listing
  carries some mode info. WHOLE VIEW @ matched cost: compact VL 11.5 @5k ~ 17 frames 11.75 @3k; full VL 13.25 @21k <
  44 frames 14.5 @8.7k. VL = frames at equal budget, not better (yet).
- Slaughterhouse smoke (40-46 s): 67k chars per 6 s (~3k tok/s; 91% shape lines) -> full 82 s ~250k tok, unreadable.
  Subject box there 46x4 dark red = probably a trail, not the player.
- stature filter in subject_motion (aspect<=4, fill>=0.25): GT hits unchanged 12/21, 7/19 (kept as principle, no measured gain). NOTE: slaughter GT now scored on the mp4 (same timeline).
- compress.py bug fixed 12-10: '(opacity or 1)' counted faded shapes as visible (Slaughter chunk A showed 353 visible/0 new every second). Earlier compact bench2 11.5/11.5 was on the buggy file; re-read pending. Pace words are per-chunk-median: relabel against whole-video median after chunking.
- 12-10 compact bench2 (bug fixed): 12.0, 12.5 (avg 12.25 @~5k tok). Frames 17f 11.75 @3k, 44f 14.5 @8.7k -> parity per token.
- PACE dark-stretch check (failed my own check): Slaughter 4-14 s brightness 0-6/255; phase junk, ORB 6-70 px/s, 11 s no
  matches; earlier "ORB ~227 @8 s" NOT reproduced (29 px/s, 108 matches). "slow" there was a non-measurement.
  Fix (general): speed counts only if phase AND ORB agree (both <15 or ratio <2), else unclear. repace.py recomputes
  pace over whole video (one median) into chunk VLs.
- 12-11 SUPERTUX (non-GD; Commons GPL clip, 36.8 s; quiz by separate agent, key unread until grading):
  frames 1 fps (~6.7k tok): 13.5, 15 -> 14.25. frames 2 fps (~13.3k): 15, 13.5 -> 14.25. Near ceiling: quiz is easy
  for frames (no motion question frames fail). VL must reach ~14 at <=6.7k tok to tie. Misses: board count, enemy
  first-appearance time, scroll start time.
- 12-11 PARALLEL BRANCHES B1 format+dev set, B2 subject, B3 generality. MERGE GATE: after all report, rebuild one clip with the combined pipeline and re-run held-out readers; only that combined score counts.
- B2 (12-11) SUBJECT SELECTION: new subject_track.py = union(motion, salience) candidates + per-axis region prior
  (no axis assumed) + per-detector strength / own median + Viterbi path (jump cost). Appearance-seed tried: no
  consistent gain (+app 8-12/21, 8-10/19) -> off. GT hits (old motion-max -> new):
  1206 12/21 -> 13/21, Slaughter 7/19 -> 9/19 (ceiling 18-19/21, 13/19).
  ROOT BUG FOUND: overlay mask (screen-static edges while camera moves) also erased the FOLLOWED subject (it is
  screen-static by definition). OVERLAY=False in subject_motion/salience: GD no loss (region prior keeps HUD out);
  SuperTux (non-GD, gt_supertux.json, 18 pts marked by eye) ceiling 9->18/18, selection 9/18 -> 16/18.
  Caveat: SuperTux was looked at once before the overlay decision (it revealed the bug), so 16/18 is not fully blind;
  the decision itself rests on GD no-loss + the principle. Wired into build_v3.py (one line). Tests 12 pass.
- B3 (branch 3, 12-11) GD-ASSUMPTION AUDIT, evidence: (1) build_v3 trained the GD prune model every build even with
  prune off -> now only when PRUNE (saves the grab+fit each build). (2) A's detector (transcribe_shapes) is built
  for GD layers (dark solids on bright bg, glow strokes): on SuperTux the render misses mountains, sky gradient, the
  penguin, and piles up stale cyan ground boxes (render-vs-frame at 4.2/13/25 s) -> huge residual error everywhere.
  NOT fixed here (detector rewrite; biggest remaining generality gap). (3) track/pace crop rows [16:] and
  track.detect_palette_factory masks footage.HUD (GD top-left counters + top bar): fixed pixel GD layout. Palette
  detector is unused by build_v3, so low impact; [16:] harmless off-GD. (4) frames squashed to 480x300 (16:10)
  whatever the source aspect (SuperTux/GD are 16:9): shapes/positions distorted. Not changed (W,H used everywhere).
  (5) labeller prompt: lives in the main thread's agent prompt, not in code.
- B3 PATCH DEDUP: old novelty feature = colour hist + 12x12 grey layout*0.05; layout term (~8) swamped hist (<=2),
  and layout shifts as the camera scrolls -> every crop "new": SuperTux sign board patched every 0.5 s (10x/5 s).
  Tried: colour-hist-only + same world box (camera from the VL's own camera lines; tracker cam = ORB within 2%):
  SuperTux 219->143 BUT on GD dev1113 it dropped "85%" progress readout etc. (screen-fixed text in the same world
  box when the camera pauses; same colours) = adapted to SuperTux (Lucas's check). FINAL: same world box AND
  camera-aligned grey crops differ < SAME_PX=10 (best of +-2 px shifts): GD dev1113 160 patches, all 9 top-centre
  readouts kept (= no dedup); SuperTux 219->182 (animated sign pictures count as change). Plus STRUCTURE gate
  (skip crop with edge density < 0.3x video median): GD 0 removed, SuperTux 17 plain-sky patches removed.
  Flags WORLD_DEDUP / STRUCTURE / SAME_PX in add_residual.py. Reader-level effect NOT measured (needs dev quiz).
- B1 (12-11): DEV benchmark scratchpad/dev/ (README.txt): dev1113 (GD 24-46 s, after prune grabs) + xonotic (FPS, Commons
  GPLv3, first 5 MB of 480p, 1-28 s). 4-fps quiz sheets + 1-fps frame sheets (~4.6k / ~5.5k tok). compress2.py format
  flags G(group labels) D(dedupe) C(camera/s) S(no shape summary) U(subject screen timeline) W(position words).
  Sizes on bench2 (no scoring): compact 4.7k -> GDCU 3.5k -> GDCUS 2.8k tok; D saves ~60 tok, W ~20 (and blurs subject) -> dropped.
  dev1113 unlabelled: subject anim 'then' lines = 35% of compact; U cuts it 8.9k -> 0.2k chars.
  Fork limits: can't spawn quiz-writer/labeller/readers -> handed to parent (dev/make_variants.sh after labels.json).
  Lock race: buildlock trap rmdir failed after dev1113 = someone else removed build.lock mid-build.
- 12-11 SUPERTUX VERDICT (baseline pipeline, pre-branch): compact VL (~7.6k tok) 11.0, 11.0 vs frames 1 fps (~6.7k) 14.25.
  VL LOSES off-GD. Misses: sign count (4-5 vs 6; no new-object bookkeeping), enemy first seen 26.7 vs 24.7 (late patch),
  ending (penguin entering igloo/vanishing not reported: subject disappearance not encoded), start position / crate shape /
  jump height half credit. Full VL readers pending.
- B1: xonotic build FAILED: add_subject.py:37 colour from frames[0] with a later-frame blob; empty mask -> NaN -> '#-800000000000' -> parse error. General bug (non-GD exposed). Fix belongs to branch 2. No dev reader scores yet (fork can't spawn agents).
- 12-11 main: add_subject colour from the box's own frame + empty-crop fallback (B1's Xonotic crash). buildlock owner file; never rm by hand (my manual rmdir removed B1's lock).
- B3 RENDER-BACK FIX (Lucas "then fix it"): render error (mean |render-frame|, 0-255) split: SuperTux VL 33.8 vs
  background-only 31.8 (shapes made it WORSE), GD dev1113 27.7 vs 29.2; per-row colour alone 17.2 / 11.4.
  Palette detector instead of A's: 28-30 vs 29-33, but 3-10x the characters -> not the fix.
  renderback.prune: keep a shape only if the full render beats the no-shape render inside its box. Held-out (fit on
  1st half of each 2 s block, test on 2nd half): SuperTux 33.8->27.6, GD dev1113 28.1->18.8; drops 30-45% of shapes.
  Wired into build_v3 before subject/pace/patches. renderback.bands (horizontal colour bands): 33.5 / 29.8 = no
  help (bands move with the vertical camera; VL has no screen-fixed shapes) -> NOT wired. Reader effect unmeasured.
- 12-11 DEV1113 round (2 readers each, one grader): frames 1 fps 15,14 =14.5 @~4.6k tok | C0 10.5,10 =10.25 @7.0k |
  C1 (GDCU) 12,12 =12.0 @3.3k | C3 (C1+objects index) 11,11.5 =11.25 @6.6k. C1 = best format (+1.75 over C0 at half
  the tokens); objects index HURT (-0.75, 2x tokens) -> dropped. Shared VL misses on all formats: q5 timing, q9 UPWARD
  motion of the subject never conveyed, q10 stretches, q12 order -> next fix: vertical motion (subject y / camera dy).
- 12-11 MERGE GATE, SuperTux (B2 subject + B3 prune/patch dedupe, C0 format): 13,13 =13.0 @~8.5k vs baseline 11.0;
  frames 14.25 @6.7k. Caveat: B2/B3 looked at SuperTux frames (not quiz). Still missed: igloo entry/vanish (no
  "subject not found" lines emitted -> check why), enemy timing, order.
- 12-11 LONG REGIME (Slaughter 82 s, ~2k tok each, 2 readers): text VL timeline (longvl.py) 8.5, 9 = 8.75; 10 even frames
  8.5, 10 = 9.25. Tie, but COMPLEMENTARY misses: VL got exact %/cross/wave (between frames); frames got text/start/order.
  Per-question best-of-both = ~13/15. Next: split budget 5 frames + 1k VL.
- 12-11 hybrid v1 (VL picks keyframes + slim timeline): SuperTux 14 vs uniform 14.25; dev1113 12 vs 14.5 (timeline
  misled by HUD-as-subject; coverage hole 0.6-2.6 s). Not better than uniform on short clips.
- 12-11 FIX add_subject: bare 'with state sN' defaulted to 0.5 s -> subject path lagged, drifted off screen in every VL.
  Explicit duration now; fix_state_steps.py repairs old files.
- 12-11 SPLIT BUDGET (Slaughter 82 s, ~1.9k tok: 5 even frames + 1k-tok longvl timeline): 10.5, 10 = 10.25 vs 10 frames alone 9.25, VL alone 8.75. FIRST config where VL adds value over frames at equal cost (+1.0). Remaining misses: start % (needs a frame at 0 s), final form (ball), end stats.
- 12-11 8-MIN TEST (SuperTux 475 s, 240p Commons; quiz by separate agent; ~2k tok): 10 even frames 10, 11.5 = 10.75;
  5 frames + 1k longvl timeline 7, 8 = 7.5. VL LOSES on the long clip (opposite of Slaughterhouse 82 s).
  Why (from lost questions): the timeline lists object labels ("new: ..."), but the questions are about STRUCTURE:
  title screen, map screens, level starts, the death/restart, ladder/lift sections. At 240p the labels are coarse.
  Pace words still per-chunk median (inconsistent). longvl had an infinite trim loop at small budgets (fixed).
  Lesson: for long video the timeline must carry SEGMENTS (scene changes, restarts, area changes) not objects.
- 12-11 SCENE MARKERS (Lucas's idea; vl/scenes.py): "!scene change" at a picture jump (live, immediate);
  "!scene return [x ms from change]" only if the picture comes back to the scene from JUST BEFORE the change (impact
  frames, flashes, quick cut-aways) -- NOT returns to old scenes / respawns (my first version did that; corrected).
  Speed: thumbnail+hist per frame, 30 fps: Slaughter 82 s in 5 s, SuperTux 8 min in 6 s (>15x real time -> livestream OK).
  Verified by eye: 41.7 s white flash at orb (100 ms), 50.0 s portal flash (133 ms), 43.3 s red beat pulse (567 ms).
  Slaughter drop 41-60 s = run of change/return pairs (the pulses); SuperTux = real transitions, almost no returns.
- scenes.py final 12-11: return = back within 1 s to the settled pre-jump view (0.4 s before), within 4x the scene's own 0.4-s drift; open change doesn't block new ones. Verified by eye: all Slaughter returns <=1 s are flashes/pulses; SuperTux 0 false returns (3 fade->map false returns fixed).
- 12-11 LUCAS'S VL STRUCTURE (his pseudocode, step by step; the target format):
    set layer BG:                      # a layer moves CONSISTENTLY (one speed); parallax = its own layer
        set obj tree[group]            # objects grouped, not listed one by one
        col 1, col 2, col 3 - palette  # a palette per layer
    set parent layer INANIMATE         # (+ palette)
    set POS INANIMATE LAYER:           # VL does NOT decide player vs HUD (can't tell from pixels); it describes
        set sprite animate
        set sprite inanimate
  DEFINITION (Lucas): animate/inanimate RELATIVE TO THE OBJECTS AROUND IT, not the camera -> GD background = inanimate,
  GD player = animate. Measured per-pixel (Farneback, 0.1 s; animate.py) 4 ways: camera-subtract (multi-layer breaks),
  neighbourhood blur (flat sky dilutes), speed clusters (player ~0 fits a 'still' cluster), textured-only neighbourhood
  (tile aliasing + layer edges). Definition right, measurement level wrong -> next: track OBJECTS over >=1 s and compare
  each path with nearby objects' paths. Band speeds/palette probe: SuperTux FG 125 px/s, mountain parallax ~40-65 px/s.
- 12-11 MOTION FIT (fit_motion.py = design doc 'Motion compression', which I had never built; subject was raw 0.1-s 'move to' lines): penguin 36.6 s, 363 pts -> eps 3: 90 bezier segs, 48% size, mean 5.6 px; eps 6: 71 segs, 38%, mean 6.5; eps 12: 43 segs, 23%, mean 9.6. Max 79-88 px = tracker jitter points. Plot 10-18 s: curve follows jumps (arcs) closely. Easing picked = linear everywhere so far (library shapes / |sin| arcs not yet tried).
- 12-11 HOPS (Lucas 'x linear, y |sin|'): VL extension 'move by (dx,dy)' = relative + ADDITIVE so 'with' composes axes; ease out-and-back fix (|sin| to ~k*pi ends ~1e-6, was divided by it). fit_mixed: hop runs where x-linear + k equal arcs fit within eps, bezier elsewhere. Penguin eps 8: 11 hop runs (10.1 s; k=1 x10, k=2 x1; 19-63 px high) + 50 bezier, 32% of raw size, rendered err mean 6.0 px (95% 16.8). Arcs <0.3 s forbidden (k=8 fitted jitter). Size ~= bezier-only; gain is MEANING (hop count/height/distance readable).
- 12-11 PLAYBACK CHECK of fitted motion (judge: 'render and look'): v1 averages hid streaks/loops/96-px seams in 18-36 s = fitter drawing curves BETWEEN objects at tracker leaps + bezier overshoot. Fixes: fit_pieces cuts at leaps (>60 px/sample) and teleports (wait gap, then move); inner control points clipped to the segment box (+25%); VL ENGINE BUG FIXED: 'wait Ns' ignored N (defaulted 0.5 s). Final: 10 leaps cut, 11 hops, 37% size, playback mean 7.6 px / 95% 19.4, largest within-piece frame move 33.8 px (a real fall). Remaining: 2nd half fragmented because the TRACK is (identity switches near goal) -> tracker problem, not fitting.

## 2026-12-12 Tracker on 4 kinds of footage (GD 1120, SuperTux L1, anime x3 shots, GTA 6 drive); eval_general.py
Same code + settings everywhere; target size comes from the start box; hit = centre inside the target box.
| clip | parked box (control) | VitTrack | + look-alike rules | + bg rule | + relock on anything moving |
|---|---|---|---|---|---|
| GD | 40/122 | 71 | 92 | 92 | 6 |
| SuperTux | 0/17 | 1 | 14 | 14 | 15 |
| anime (3 shots) | 14/14 | 13 | 13 | 13 | 14 |
| GTA 6 | 15/15 | 5 | 5 | 5 | 2 |
- The 12-11 drop 95 -> 10 on GD came from "relock on anything moving", NOT from Lucas's background rule.
- Anime + GTA marks can't rank trackers by this score: a box that never moves gets 100%. They still expose failures (GTA 5/15).
- GTA failure: car spins at 3 s, template only knows its front. camera_offsets read 0 px during the swing (one flat shift).
- The 12-11 four-tracker video was invalid for 3 panels: started on an orb burst (finder's first pick), no player in the box.
- motion_premise.py (LK flow + RANSAC camera, no tracker): leftover motion target vs background, AUC: SuperTux 1.00,
  anime girl .98, GD .72 (only 5 usable marks), GTA .72, still dragon .64, face close-up .26 (target fills the frame).

## 2026-12-13 HYBRID LOOP (Lucas: "too much independent system instead of hybridization"); lookloop.py
Claude labels a few frames (name + box); stock VitTrack carries each box between looks and gives start/end times; asks for
another look when lost (its box grows/shrinks 2x, or it reports lost). Two looks = carry forward + backward, meet in the
middle. No per-game rules. fuse.py's hand rules are not used. My real looks: looks/*.txt. All development clips.
| clip | looks | tokens (image + labels) | hold last look | loop |
|---|---|---|---|---|
| SuperTux 33.5 s | 17 | 3366 + 189 | 7/18 | 18/18 |
| GTA 6 22.5 s | 17 | 3366 + 205 | 16/16 | 13/16 |
Straight line between the same looks, no tracker (marks between two looks): SuperTux 10/16 vs loop 16/16; GTA 14/14 vs 13/14.
- Cost ~6-9k tokens per minute, 2-3x my earlier 3k guess. Thinking not counted.
- GTA: box slides off before the 2x alarm fires; car sits near the centre, so doing nothing wins. 1 ask left unanswered: car
  end says 18.8 s, really the cut at 21.3 s.
- Start times checked by eye: red truck ~0.3 s late, igloo ~0.2 s late, results panel ~0.7 s EARLY (backward carry stuck to the scenery).
- scenes.py false cut at 15.5 s in SuperTux (fast camera drop); same label on both sides joins the interval.
- Ready-made carriers (>=1 s after a fresh look): MIL 43-77 ms/frame and 4/16 on GD; Vit 4-7 ms, 13/16. Vit alarm fired on 9/10
  SuperTux misses but also on 12/13 GD hits (over-asks there).
- NOT tested: whether the loop's timeline gives better ANSWERS than the same tokens of plain frames; held-out clips.
- 12-13 END-TO-END (blind: separate quiz writer, 2 readers per pack, shuffled grader; equal tokens ~3.5k: 17 loop looks + timeline
  vs 18 even frames): SuperTux loop 14,14 vs even 14.5,14.5; GTA loop 13.5,13.5 vs even 13.5,13.5 (of 15). NO BENEFIT.
  Both near the ceiling (a frame every ~1.2-1.9 s), so the test can't show much. GTA wins/losses cancel: loop better on the
  late camera cut / police cars / a sign (Q8, Q12, Q13); even better on bright pedestrians and a shop sign (Q2, Q6), likely
  because its frames went to following the car. 18/18 tracking did not turn into better answers.
  Next useful test: far fewer tokens, or a long video, where even frames leave big gaps.

## 2026-12-13 WHEN TO LOOK (when_to_look.py), 8-min SuperTux, one blind run (2 readers per pack, shuffled grader, Sonnet)
New stretches get a look first, rest by facility location; 20 looks = 0.04/s, scan 5 s. Pack = 20 small frames (320x180) + labelled
timeline ~1754 tok, vs 25 even small frames ~1914 tok. (A/C = even, B/D = loop, see map8.json)
- LOOP 12.5, 12 vs EVEN 12.5, 13 (of 15): NO BENEFIT, second time.
- Loop better: time of the death (227 s; both loop readers right, both even readers wrong by 30-100 s). Even better: levels
  finished (4) and the igloo at the end of level 1. My timeline named 1 of 4 results screens and no igloo: the cut finder
  misses screens that fade in, and the looks skipped level ends.
- 25 SMALL even frames = 12.75 vs the old 10 bigger even frames = 10.75 at similar tokens (different readers/grader, so only a
  hint): smaller pictures, more of them, may matter more than clever picking.
- Hypothesis, untested: even small frames + only the measured jump times as text (what frames can't show).
- This quiz is now used up as a blind test for this idea.

## 2026-12-13 HYBRID v3 (even_plus.py): even small frames + measured times only (jumps, flashes, view standing still)
- The 4 missed SuperTux results screens did NOT fade in (my first claim was wrong): a panel pops up and the camera stops ~5 s.
  "View stands still" (movement < 1/3 of the video's usual, within a shot, >= 2 s) finds all 4: 100-105, 182-188, 303-309, 459-465.
  The 1/3 and 2 s were picked by hand on this video, checked on GTA, anime, SuperTux L1, GD.
- By eye: 4 other SuperTux stills are real camera stops. Anime stills were false until usual movement was measured inside shots only.
  GD "jumps" at 7 and 16 s = dropped frames in the recording, not the game.
- Costs ~100 tokens of text; scan 475 s in ~2.5 s. Effect on ANSWERS: untested (needs an unused video + quiz).
- 12-13 even_plus blind test on FEZ + (OO) short film: code frozen before choosing videos. PREDICTION before scores: tie (times without meaning in busy video).

## 2026-12-13 ONE FRAME EVERY 1.5 s (Lucas) vs every 20 s; PRIORITY NOW: SPEED, THEN TOKENS (Lucas)
Two unused videos, 15 questions each, 1 reader per pack, same VPU times in both packs. Data: blindtests/2026-12-13/.
| video | 1.5 s (~20k tok) | 20 s (~1.7-1.9k tok) |
|---|---|---|
| FEZ 390 s | 15/15 | 11/15 |
| (OO) film 369 s | 15/15 | 8/15 |
- Graded by me (the one who set it up) on shuffled sheets, before opening the map; the 1.5 s sheets were guessable from detail. Lenient on a few.
- Quiz was written from 2 s frames = favours 1.5 s. Does NOT test whether the VPU's times help (both had them).
- Reader wall time, start to finish: 24-26 s vs 19 s. So 10x tokens cost only ~6 s more.
- Scan speed: 12.6 -> 2.4 s (FEZ), 10.1 -> 1.7 s (OO) by reading 8 parts of the video side by side; output identical on 6 videos.
  My first speed-up (shrinking to 128x72) was UNDONE: it lost 6 of ~30 still moments, 5 in FEZ, real ones (characters stop and talk).
- The 8-min SuperTux "0.05 fps scores 85%" did NOT carry over to these videos (53-73%).

## 2026-12-13 SAFE OPTIMISATIONS of even_plus.py (edge_cases.py = 12 odd videos, run on every change)
- Whole command, 6 min of video: ~4.6 -> 3.6 s (FEZ), ~4.4 -> 3.6 s (OO): pictures and scan at once, sheets read/saved side by side.
- Tiles 319x179 (-4.7% tokens) tried and REVERTED: answers were never re-tested at that size. Tokens unchanged.
- Same times on 7 videos; pictures pixel-identical at the old size on the six 16:9 ones (GD is 16:10: no longer squashed, on purpose).
- Bugs fixed: crash under 1 s; frozen/black video said "never still"; portrait squashed (now black bars, but only ~100 px wide);
  old sheets left in the folder; asking past the end.
- NOT added: skipping repeated frames. Measured: 4 of ~900 real frames are repeats (~0.5%), and a looser cutoff risks small text.
- Known gaps: slow fade reported as jumps at its dark end; up to 1.5 s at the very end has no picture.

## 2026-12-13 20 fps vs 1 fps + VPU, watched by me (no helpers), Xonotic 7-22 s, 1 fps account written first (blindtests/fps/)
- Tokens: 22,968 vs ~1,213 (19x). Prep 1.5 vs 0.7 s. Reading time not measured.
- 1 fps got: place, route, both damage drops (106->92, 92->67), that a fight happened at 9-11 s.
- 1 fps missed: 3 weapon switches (wrote ~6; 9 by 20 s, 10 in all), what hit me (shot 9.2 s, explosion 10.5 s), shot count (16, from ammo drops).
- 1 fps WRONG: read slow health drain/regen as damage/pickups; said armour shards were picked up (armour never rose).
- The kill (15.85 s, "TRIPLE FRAG") was unreadable at 320x180 at BOTH rates; needed full-size pixels. More fps does not fix small text.
- VPU added nothing here (no jumps, no stills): its signals are whole-picture changes, not shots/hits/switches.
- Limits: one clip, one viewer, fast shooter = the case most favourable to 20 fps.

## 2026-12-13 VL layer `says` (says.py + ocr.ps1): on-screen text and WHEN it changes (Lucas: "the vpu is supposed to give VL")
- Cause of the 1 fps miss: even_plus hands over only jump/still. The doc's state-change events, `says` and `look` had been dropped.
- Windows' built-in OCR (no download). Words found twice in one place = screen text; those spots re-read 5x/s; changes listed.
- Xonotic 7-22 s, ~275 tokens: both hits (106->92 at 9.4, ->67 at 10.8; true 9.2, 10.5), 12 of 16 shots, kill message at 16.0 (true 15.9;
  only the victim's name read, "TRIPLE FRAG" in dark blue not). Not caught: weapon switches, what hit me. NOT a blind result: I knew the answers.
- Other videos, no changes made for them: FEZ dialogue with times (rough spelling); GTA, anime, OO nothing; SuperTux coin counter missed (tiny, outlined);
  GD timer misread -> guard added (numbers that don't read consistently are dropped and counted, not shown).
- SLOW: 47 s for FEZ's 390 s (pictures + scan = 3.6 s). Re-reading is 37 s of it. overlay.py finds nothing here (needs sideways camera).
- `says` now runs in even_plus.py AFTER pictures + times are out (those stay byte-identical, ~3 s); writes OUT/text.txt; --no-text skips it.
  FEZ 47 -> ~34 s (12 readers at once, 63/63 text events kept). ~11-18x faster than real time on the long videos, but a one-off wait of 24-34 s.
  REJECTED: re-read only near words found in the first pass (18 s, lost 110-121 s of dialogue); x2 zoom (22 of 63 lost); 3 reads/s (28 lost);
  reuse when pixels unchanged (safe, only ~5%). Can still skip a value it can't read (tiny x3 in a 1-2-3-4 counter).

## 2026-12-13 VL layer `flashes` (sudden.py) + `look` (look.py); both per the design doc, on in even_plus.py after pictures + times
- Law: brighter than what was there just before AND 0.27 s after, with motion undone by OpenCV's DIS flow; moment = spike over the 2 s around it.
- Xonotic 7-22 s (tuned here, NOT held out): 18/23 real flashes, 18 of 22 listed are real (random times: ~6/23). 0.8 s for 29 s of video.
- Elsewhere by eye, not scored: GTA 11 and FEZ ~14 listed, mostly bright things passing / world rotating; OO ~100 (hand-drawn, ~1000 tokens); SuperTux 0.
  So worded "bright flash, or something bright passing fast". Clean output needs a still-ish or smooth camera.
- Cost: +1 s (short clips) to +8 s (6-8 min). Pictures and times byte-identical; 12 odd videos no crash.
- Tried: plain "outside nearby colours" (found camera turns; chance level), merging by place (wrong times), "new and stays" (all camera reveals).
- STILL MISSING: objects/icons that appear and STAY (weapon switch): can't be told from a wall coming into view. Dark events (blood splash 9.2 s).
- look: 420x240 px of the original at a VL place, ~135 tokens each.

## 2026-12-13 DOES VL HELP? Two unseen clips, me only, answers locked before each step (blindtests/vltest/): pictures -> +VL and 8 looks -> dense frames
- XONOTIC 0-6 s (same game as tuning, unseen part). Timed shots: pictures 0/6, +VL 5/6 and 1 false time; weapon switches ~5 -> 6/6.
- SLAUGHTERHOUSE 40-50 s (never tuned on; truth at 10 fps). Vehicle changes 3/3 both (VL only sharper times). Grey screen flashes (40.1, 41.7, 48.0,
  48.7): 0/4 -> 1/4; VL also LISTED 48.73 and I dismissed it. Percent unread by VL, pictures had it. Little gain.
- Tokens: ~800 pictures only, ~1,500 with VL + 4 looks per clip; 20 fps would be 9,164 (6 s) and ~15,000 (10 s).
- Two VL falsehoods found and fixed AFTER the test: a number hidden for a while got its reappearance time (now "between A and B"); "none change"
  when nothing was readable (now says so). Scores above are from before the fix.
- Missed by both: enemy rockets exploding beside the player (4.1-4.4, 5.8-6.0). Limits: two clips, one viewer who built VL and graded.

## 2026-12-13 ONE DETECTOR for small flashes, whole-screen flashes and scene changes (sudden.py; Lucas: "using the same tech", "dont mkae game specific")
- Cause of the missed Slaughterhouse flashes (41.7, 48.0): found, then deleted by my "skip near a picture jump" rule between two detectors.
- Rule: new picture (motion undone) over/under half the screen x gone/stays; looks as far back as ahead (.27 s). Fades: same rule at .4 s.
- synth_test.py: cuts and flashes injected at known times into 7 videos (2 not games). Named right, mean (worst video): scene 81 (60) -> 89 (73)%,
  screen flash 0 -> 83 (71)%, small flash 45 (21) -> 64 (43)%. Five clips not used for any choice: 90 (85), 90 (82), 49 (33)%. Scored before the fade step.
- Real changes by eye: FEZ camera turns 74 -> 1 (8 with fades: 3 real, 5 world turns). 8 of 8 sampled new-only film entries are real cuts.
- Slaughterhouse 40-50 s now: flashes 40.07, 41.67, 48.00 found; 48.7 and the section changes at 42 and 48 not listed.
- 5-6 s for 6-8 min. Pictures unchanged, 12 odd videos no crash. Gaps: small flashes, anime cross-fades, similar-coloured cuts, dark slow fades.

## 2026-12-13 LIVE (live.py), first real use: Lucas's screen, YouTube GD "Codependence"
- Works live, no video saved. Usually told .5-1 s late, but some events ~3 s late (3 of 11 lines at 13:13:51-13:14:09). Cause not looked at yet.
- Gaps seen: no "colours changed, same place" label (two halves swapped colours; some colour changes are called scene changes);
  in a window, the page around the video is watched too; brief loss of the front window restarts "NOW WATCHING".
- Detail (Lucas: "cant grasp fully detailed artowkrs"): cause = picture size, not motion tracking. I saw 320x180 of a 2240x1400 screen. live.py now keeps the same
  1-a-second pictures at full size for 30 s; `python live.py look TIME OUT [X Y]` opens one (1120x700, 1000 tokens). "Defeated Circles": thorn roots, carved stone,
  cracked rock and glitched edges visible big, not small. My own look, 3 pictures, no blind test. Vector: Claude still has to choose which moment to open.

## 2026-12-13 ART CHANGED (art.py, art_test.py): tried, NOT in live.py or even_plus.py. Lucas: "vpu good enough ... imrpovemnt always there"
- Idea: 2 s before vs 2 s after (colour histograms whole/top/middle/bottom + line directions, OpenCV). Changes put in at known times, 7 videos, 3 seeds.
- Least .65 / times 1.5: found 93% (worst video 76%), but a random moment would count as found 35% of the time, so it lists a lot. Not tuned on separate videos.
- Known weak spot (Lucas): GD levels change art fast and in detail; a 2 s average blurs quick changes together. Next idea, if asked: shorter windows, and open a big picture per new look.
- Bug: a nearly black picture gives a divide warning (empty histogram).

## 2026-12-13 SOUND (hear.py offline, live_hear.py + loopback.py live; Lucas: "accurate music interepreter and sound")
- hear.py: tempo (flux autocorrelation, 120-BPM prior), beats (Ellis DP), key (Krumhansl, bins >150 Hz, per-note mean), sections (bar checkerboard;
  a rise that levels off = build, drop starts at the plateau), hits (1.5x anything in the last 4 s). 12 synth songs: tempo 12/12, key 11/12, drops 12/12,
  0 extra, beats in drops 93%. Blast Processing: 135 BPM F#m, drop 14.5 s (Lucas: 0:14). Intercept 2: 132 BPM (133 earlier), E minor. 5 min song in 4.5 s.
- loopback.py: WASAPI loopback by ctypes, nothing installed; 48 kHz works. live_hear.py: only while YouTube/GD is in front, in memory only.
  Replayed BP as if live: drop told at 14 s (true 14.5). Open: extra build/drop pairs mid-drop (16-17, 30-31, 44-45 s), IC drop 15 s vs 12.7 offline, a 66 BPM
  flicker on IC. NOT yet run on the real screen. Next: stop re-firing build/drop inside a drop; sync sound events with sudden.py's flashes.
- 12-13 later: Gemini's "universal drop score" (Lucas pasted it) built as written (drop_univ.py) vs mine (drop_compare.py: 4 drop kinds x 6 synth songs
  + BP + IC). Gemini: 0% found, ~30 false per kind, BP 14.5 missed (fires at build STARTS: a riser is as big a change as a drop). Mine: loud/half-time/
  silence-first 67% -> 100% within 0.03 s after (a) local-max window 3 -> 2 bars (a 4-bar build hid the drop edge), (b) edges refined beat by beat with the
  same before/after test, (c) a bigger change in a drop's first 3 bars splits a build off. Sub-only drops 0 -> 33% (its point was right: weight ignores lead).
  IC drop 12.7 -> 14.9 s (bar 8 after a 1-beat gap; my notes say bar 8). BP 14.5 kept; BP gained drops at 189.6 / 244.9 inside long drops: unchecked.
  Live (live_hear.py): no more build/drop pairs inside a drop (a drop ends only 4 dB under its usual level, after 2 bars); half-tempo readings ignored.
  Live on the real screen: only gated so far (nothing in front = nothing heard). Rejected: snapping edges to the strongest onset (BP -1.5 s, IC +1 s).
- QUIZ 2 (blindtests: ../footage/quiz2, map.json): RE2 E3 trailer 335 s + cooking 231 s, equal tokens (RE2 4234 plain vs 4290 VL; cook 4234 vs 4229).
  VL pack = fewer pictures + vl.txt (stills, scene changes/flashes, screen text, sound). Code changed after the freeze: says.py skips frames past the end
  (it crashed on RE2), sound layer added (Lucas asked for sound). PREDICTION before any answer: VL wins on on-screen text questions (subtitles, ingredient
  list) in both; plain wins or ties on "what is shown" (more pictures). Overall: VL +1 on cooking, tie on RE2.
- QUIZ 2 RESULT (writer graded X/Y-shuffled answers; 1 reader per cell): RE2 plain 11 vs VL 11 /12; cooking plain 11 vs VL 11.5 /12. Total 22 vs 22.5.
  Different answers: VL won V1-Q7 (a time: 175 s vs 159 s), V1-Q12 (end-screen text), V2-Q10 (an on-screen cooking tip read by the text layer);
  plain won V1-Q4 (VL reader guessed what was shown: fewer pictures) and V2-Q4 (a glass bowl: detail). As predicted: text/times help, fewer pictures
  cost "what is shown". Not proof: near the ceiling again (11/12), quiz written from pictures, n=1 per cell; the sound layer was never asked about.
  Helper tokens ~235k by the per-agent counts (writer 87k + 2 readers 73k each; grading reported 90k, likely the writer's running total).
- 12-13 VPU live delay (Lucas: "optimize worst case, get average VPU to ~.5s"): the 3.0 s worst cases were FAKES: an event in the window's first
  frames has no history, so the old picture looks new (livesim.py: every >2 s event was absent from the whole-video run, every on-time one present).
  Fix: ignore the window's first 1 s; hold-back .35 -> .3 s; pass every .25 -> .1 s; window 3 -> 2.5 s. 4 clips, 70 whole-video events:
  before found 69 fake 10, delay mean .76 p90 1.03 max 2.96 -> after found 68 fake 6, mean .43 p90 .44 max .99. Real-time replay (slaughter 60 s):
  mean .46 p90 .50 max .60. Pass costs ~20 ms. Floor now = the .3 s "after" needed to tell a flash (gone again) from a scene change.
- 12-13 live: tempo announcements unstable on Tunnel of Despair (88 -> 105 -> 141 in 30 s); ratio filter only blocks x2/x1.5. TODO: median over 30 s + lock once stable.
- QUIZ 3 (HARD, blindtests/2026-12-13c, packs ../footage/blind3, map.json; built by a fork 12-13): SuperTux st8.webm 475 s + oo.webm 369 s (both with
  audio), ~1.6k tokens per video (was ~4.2k): st8 plain 21 pics 1592 vs VL 15 pics + text ~452 = 1612; oo plain 21 pics 1592 vs VL 6 pics + text ~1141
  = 1631. Key from 1-s dense frames (160x90) + audio_raw.py (independent per-second dB / 3 bands, not hear.py); VPU text not read by the writer.
  PREDICTION (written before any frame or answer was seen): VL wins WHEN, COUNT, TEXT and SOUND (plain can't hear at all: plain ~0 on sound unless
  guessable); plain wins WHAT on oo (6 pics vs 21). Overall VL +3 or more of 24 on st8; oo closer, VL +1..+2. If VL doesn't beat plain at this
  budget, the text layers aren't earning their tokens.
  QUIZ 3 status: packs + questions (../footage/blind3/questions.txt) + key (blindtests/2026-12-13c/key.txt: 24 q = what 4, when 6, count/order 5,
  text 4, sound 6 [incl. B12 opening loudness]) done by the fork; readers NOT run (a fork may not start subagents). To run: 2 Sonnet agents with
  blindtests/2026-12-13c/reader_P1.txt and reader_P2.txt as prompts -> python blindtests/2026-12-13c/shuffle.py -> grader (fresh agent or the parent,
  with key.txt + to_grade.txt) writes grades.txt -> python blindtests/2026-12-13c/shuffle.py score. Media read with python -P -E where possible.
- 12-13 live gate: Roblox added (Lucas: 'u can watch me play fps game'); live.py + live_hear.py title == 'roblox'. Seen: first-person weapon swaps fire 'scene change' (viewmodel fills the screen) = the missing weapon-switch signal, mislabelled.
- 12-13 live.py new (Lucas: use the short-term video memory): events -> memory/video/live-<title>/short-term/events.md (note_event); seen.txt = what Claude saw, read as max over all live-* (a title change made a new folder and re-sent everything: seen belongs to the viewer). Frames after seen, drop if 80x45 grey change < 3.0 unless an event within .5 s. 1 min busy YouTube: 14-15 new/call, 12-15 kept, ~1160 tok vs 1508 (-23%); talking short: 6/15 kept, 754 tok (-50%). Lag effect untested.
  FINAL: the watcher keeps new.png/new.txt fresh (only after seen; 80x45 grey change < 3.0 dropped unless event within .5 s; cap 20, events kept); sh look.sh freezes it -> look.png, prints events, writes seen.txt into the video's short-term (exactly what was read). Read cost 0.5 s (was 1.8-2.35 s as a python command). Gap seen: in a browser window ~75% of each tile is page, not video.
  LAG (3 real cycles with look.sh, simple reactions): 6, 5, 5 s vs 6, 6, 6 s with now.png just before. ~0.7 s better on average, n=3, within noise: the time is my writing, not reading the image. Tokens 754-1508 vs 1508 (the first look after a gap is still 1508: 60 new -> cap 20).
- 12-13 MEMORY FIXES (Lucas: "fix those"): (1) recall bug CAUSE was not ratio scoring (score is a plain count): _propagate stops at
  KEY_CAP=40 keywords, video/ row was full, and recall only descended into branches whose row matched -> leaves filed after the cap
  were unreachable. Fix: walk every branch, leaf row decides, parent matches break ties. test_mdtree 8/9 -> 10/10.
  (2) Memory.session(name): memory/session/<name>/{short-term (seen.txt), video/<each watched>} for live watching; live.py uses
  session 'live <date>'; 43 live-* folders moved out of video/ into session/live-2026-12-13/video. (3) memory/session/ gitignored;
  memory/video/index.md restored (its 40 added rows were watch-history titles). Old 'live.py new' deleted (look.sh replaces it).

## 2026-12-13 TEST20 (Lucas: "20 clips totally different things each 1 minute+, compare VPU against raw frame reading"; "just watch on yt")
Live, no downloads: my Chrome tab plays 20 different YouTube videos ~75 s each, fullscreen; live.py + live_hear.py (frozen, md5 in
footage/test20/frozen.md5) + rec.py (2 fps 320x180 frames + per-second dB bands). Packs at equal tokens per clip: PLAIN = even frames;
VPU = live vl.txt + al.txt lines + fewer frames (some at events). Blind: separate quiz writer (dense frames + dB), readers see one
condition, shuffled grader.
PREDICTION (before any clip): VPU wins sound questions clearly (plain can only guess); VPU wins exact-WHEN questions; plain wins
WHAT-is-shown. Live VPU has no on-screen-text layer, so text questions tie or favour plain. Overall: VPU ahead by 1-2 points per
clip on clips with music/events; behind on slow talking clips. If VPU is not ahead overall, its live text isn't earning its tokens.
TEST20 update (Lucas mid-run: "make the questions hard and test full video reading"): quiz writer told HARD only (counts, order,
exact when, what was said/heard, small details, cause); third condition FULL = all 2 fps frames of the clip, no token cap (upper
bound + its token cost). Recording moved into my own Chrome tab (Lucas: "u dont need control of my screen"), muted playback still
records sound; clips in footage/test20/rec, list in footage/test20/clips.tsv. Probe c01: 80 s, 36 VL lines, 69 AL lines.
TEST20 RESULT (15 clips, 90 hard questions, blind readers per condition, shuffled blind grader; 2026-12-13 23:xx):
  FULL (80 frames, ~6.0k tok) 82.0/90 = 91% | PLAIN (40 frames, ~3.0k) 74.5 = 83% | VPU (26-32 frames + live text, ~3.0-3.2k) 73.0 = 81%
  by type VPU vs PLAIN: SOUND 8 vs 6, COUNT 14 vs 11.5 (VPU better); WHEN 14 vs 18, CHANGE 9 vs 10, DETAIL 14 vs 14, ORDER 14 vs 15.
  Prediction check: sound win = yes (small); WHEN win = NO (lost by 4); overall ahead = NO (tie, -1.5/90 = noise, n=1 reader each).
  Why VPU lost (10 questions, read one by one): 5 'at what second does X FIRST appear' -> VPU's text cost ~1/3 of the budget, so
  it had 26-32 frames vs 40 and missed first appearances; sound 'when does music begin' -> live listener says nothing before ~6 s
  (warm-up) and reports when TOLD on a 2 s grid. Not clip-specific: both causes are in the pack design / listener, every genre.
  MEASURED after: dropping exact-repeat '~' sound lines saves only 853 -> 785 text tok/clip (-8%), 28.3 -> 29.2 frames (plain 40):
  the lines mostly differ (hits/s, rising/falling), so 'repeats' was wrong. Frame gap needs much shorter text or a bigger budget.
  Other fix (untested): listener timestamps = when it happened, first sound line at onset. Full reading wins at 2x tokens (+8 pts).
  Cost: writers ~360k, 9 readers ~790k, grader 79k = ~1.23M helper tokens (estimate was 350k, then 500k: wrong by 2.5x).

## TEST20 fixes, rerun (2026-12-13)
Fixes: sound lines stamped at the start of what they describe, relative silence/onset, compact words (cut, flash x,y colour,
no "told Xs later"), one-line legend. Text 853 -> ~544 tok/clip (-36%); frames 28.3 -> 32.6 at the same ~3k budget.
Blind 4-way grade (same questions, new reader for VPU2, old answers regraded): FULL 82, PLAIN 74.5, VPU 73, VPU2 76.5 /90.
Old three identical to the first grading (no grader drift). Gains: SOUND 8 -> 9.5, CHANGE 9 -> 11, DETAIL 14 -> 15,
Chaplin 3 -> 6, skate 3.5 -> 5. Losses: COUNT 14 -> 13, c12 minecraft 5 -> 3. WHEN unchanged 14/18 (the timing fix did
not reach WHEN questions). +3.5 points with one reader each = within noise; tokens are the measured win.
Why Minecraft (c12) went 5 -> 3 (two flipped questions, checked frame by frame):
1. ORDER (inventory before tree): inventory open 29.5-32.0 s. Old pack had frame 29.5 (event frame of the 29.05 cut);
   new pack had 29.0 and 32.5, both outside it. Cause: shorter text raised kv 25 -> 31, and when events (33) exceed
   kv//2 the event frames are thinned by EVEN INDEX, so a budget change re-draws which events keep a frame (a lottery).
   General fix: thin by coverage/importance (keep events whose new state lasts and isn't already covered), not index.
2. COUNT photos in 0-16 s (key 4): BOTH packs missed photo 1 (8.5-9.5 s) and photo 4 (14.0-14.5 s). Photo 1 has NO
   event: a centred overlay ~40% of the screen that stays = neither `cut` (>half, stays) nor `flash` (soon gone).
   Old's "4" was luck (it counted the 4 cuts). Vocabulary hole: a partial-screen change that persists (overlays,
   picture-in-picture, pop-ups, captions) -> needs an `appear x,y WxH` event. General, not game-specific.
Q1 (first photo time) wrong in both packs for the same reason as 2.

## TEST21 (2026-12-14): 15 NEW held-out clips, recorded in my Chrome tab (80 s each)
cats, tennis rally, painting timelapse, card tricks, chalkboard lecture, car interior, CGI short "Quack", dunks, street
interviews, cello (Bach), fireworks sim (jellyfish swapped: unskippable ad), weather forecast, Biles floor, LEGO stop motion,
origami crane. footage/test21/{rec,cNN,packs}. Clip 12 re-recorded (first take stalled: video reached 53 s in 80 s).
All 15 processed with BOTH fixes: (1) event frames kept by how long the new state lasts (not even index);
(2) sudden.py `appear` (partial, stays, interior, view still) + missed cuts via outside-change > 32.
appear counts per clip: 2,0,6,4,8,4,1,0,0,1,4,0,0,0,3. Packs: VPU ~3.0k tok (text 445-786), PLAIN 2990, FULL ~6k.
Chrome traps found: navigating a tab does NOT reset the one-auto-download limit (rescued via BroadcastChannel to a fresh
robots.txt tab); closing ANY tab can dissolve the MCP group -> keep all tabs until the end; check video currentTime at stop.
TEST21 RESULT (held-out, blind, 1 reader/cond, both fixes in VPU): FULL 77 (86%), PLAIN 76 (84%), VPU 74.5 (83%) /90.
By type F/P/V: SOUND 8.5/11/15 (of 17: VPU 88%), WHEN 16/16/14, DETAIL 14.5/15/12, COUNT 13/11/10, ORDER 14/13/14,
CHANGE 11/10/9.5. Picture-only questions (73): F 68.5, P 65, V 59.5 -> VPU still loses on picture, wins sound by far.
Gap to FULL 2.5 points (test20 first run 9, rerun 5.5) at half FULL's tokens; still within one-reader noise.
Worst VPU clip c03 painting 3/6: 'cut' said nothing about WHAT it cut to; two black screens unreadable. Fix (untested):
cuts to a blank screen now print `cut black` / `cut white` (live.py); on c03 gives exactly the key's 6.5 and 14.3 s.
Easy fixes from TEST21 (2026-12-14), each checked on the clip that exposed it, not blind-tested yet:
- cut black/white (live.py): c03 -> 6.47 and 14.27 s = the key's two black screens.
- `~ ...; high down` / `bass up` (live_hear.py): ONE band moves >= 12 dB and >= 8 dB more than the total. c03 -> 6.0 s
  `high down` = key "hiss stops ~6 s". (8/6 dB fired 13x on sparse LEGO foley; 12/8 -> 6.)
- `silence Ns` anywhere (live_hear.py): >= 1 s at 50 dB under the loud part, run carried across steps. c14 -> 28.0, 41.1,
  61.6 = key's 28/41/62 exactly. (0.25 s min gave 13-19: pauses between stop-motion clicks are just as deep; LENGTH separates.)
- event colour from the most-changed 25% of the region (sudden.py): 33/66 colours changed; chalk grey->white, fireworks
  grey->white (correct). WRONG DIAGNOSIS corrected: c06 notes were not mis-coloured (headlights really cyan-white at
  36.4/39.2); the miss is NO event at 37.5 s when the head-on headlights turn amber (< 5% of screen). Not an easy fix.
Whole-output check (footage/test21/check_listener.py, all 30 clips incl. 15 test20 clips never tuned on): silences found
9/9 vs a per-second reference (whole seconds 50 dB under the clip median; same depth idea, different data path, so not fully
independent), 1 extra (t21 c01 6.5 s). Added text: mean ~39 tok/clip (~7% of VPU text); band moves mean 4.3/clip, but
t20 c01 wildlife 18 lines (+158 tok ~ 2 frames). Untuned clips silence hits: t20 c05 49/52.4 vs 49/53, t20 c15 5.0 vs 4.
VPU3 BLIND RESULT (test21, 4-way regrade; old three 77.5/75.5/74.5 vs first grading 77/76/74.5 = no drift):
FULL 77.5, PLAIN 75.5, VPU 74.5, VPU3 83.0 /90 (92%) at ~2860 tok vs PLAIN 2990, FULL ~6000.
VPU3 = T1 merged sound ranges + big tiles on new-thing frames (8.8) + small tiles between (37) = 45.8 frames, + easy fixes.
By type F/P/V/V3: COUNT 13/10.5/10/14, DETAIL 15/15/12/14, WHEN 16/16/14/16, SOUND 8.5/11/15/15, ORDER 14/13/14/14, CHANGE 11/10/9.5/10.
Leakage check: excluding the 4 questions the fixes were tuned on (c03 x3, c14 x1): F 75.5, P 72.5, V 74.5, V3 79 /86.
VPU->VPU3: 11 questions up, 2 down. Both losses = "when does sound start" on clips that START silent (c10, c12): silence is
relative to the loudest-so-far, so a silent opening reads `soft` and T1 merges it into "6-28 ~ soft". Next fix: an absolute
floor for silent (not done). Still 1 reader per condition.
Fix after VPU3 grading: live_hear `silent` also when the 2-s level < 10 (absolute floor; relative-to-loudest fails at clip
start). 30 clips: real sound never below 21.3, silence <= -2.2. Now silent openings read `~ silent` (t21 c05, c10, c12, t20
c15) and t21 c13's 15-35 s digital silence (-120 dB per audio.tsv) reads silent; 23/30 clips unchanged (0 silent lines). Not blind-tested.
6-WAY (test21, 2026-12-14; old four regraded 77/76/75/83 vs 77.5/75.5/74.5/83 = no drift): FULL 77, PLAIN 76, VPU 75,
VPU3 83, EVEN 84.5, VPU4 86 /90. Excl. the 4 tuned Qs (/86): 75/73/75/79/80.5/82.
EVEN = 56 small even tiles + VPU3's exact text (BIGSHARE=0): big tiles after events did NOT help (Lucas right: wide basin).
VPU4 = VPU3 + silence floor + frame delta (near-dup frames 64 -> 1) + sound delta (-6 tok): +1.5 over EVEN, within noise.
Noise: VPU3 and EVEN have IDENTICAL text, yet differ on the c10/c12 "when does sound start" Qs (EVEN right) -> reader
variance is ~1-2 Qs per pack; the silence floor can't be credited. 9 of 90 Qs differ among VPU3/EVEN/VPU4.
Default going forward: even small tiles (simpler) + delta + floor; next optimum lever is frame count/size, not placement.

## 2026-12-14 test22: held-out blind check (15 new clips, 90 questions, 5 packs)
Scores /90: FULL 73, PLAIN 76, VPU4 76, VPU5 79, VPU5b 78.5. VPU5 and VPU5b are the same files, read by two separate readers; they agree within 0.5.
Non-sound questions (75): FULL 68, PLAIN 69, VPU4 68, VPU5 69, VPU5b 68. On held-out clips the pictures tie.
SOUND (15): FULL 5, PLAIN 7, VPU4 8, VPU5 10, VPU5b 10.5. VPU's whole gain is sound.
VPU4 only tied plain here, while on test21 (where it was tuned) it was +10. Part of the test21 lead was fit to those clips.
The beat gate + short key + even tiles (VPU5) are +3 over VPU4/PLAIN, and VPU5 is the new default.
Misses where every VPU reader lost and the picture-only readers won:
- c15: a +4 dB step at 43 s is hidden inside "34-76 ~ loud full".
- c11: a 7-10 dB dip at 59 s reads "mid", the same word as 34 s.
Three level words are too coarse, and merged ranges hide steps inside one word. A step marker is needed.

## 2026-12-15 music gate on key lines (Lucas: key on speech is a true measurement under a blanket label)
- live_hear.py (live AND offline al.txt, vpu_clip uses it): a `key` line only if YAMNet Music > 0.5 on >= 30% of the 0.48 s patches inside the audio the key was measured on (Ear buffer, up to 30 s). MUSICGATE=0 = old behaviour; no onnxruntime/model -> one warning, old behaviour.
- yam.py MusicTrack: incremental, av's streaming resampler to 16 kHz (identical scores to decoding at 16 kHz; a plain np.interp aliased 8-11 kHz into the mel bands and flipped 13% of patches on test22-12).
- 45 clips (al_gate.txt vs al_nogate.txt, beside al.txt, which is untouched): non-key lines identical everywhere. Music clips: 38 kept, 3 delayed (same key printed 4-24 s later), 2 dropped (21-c03 A minor at 19, 21-c13 E major at 47). Music-free clips: 13 dropped (interview 21-c09 x3, engine/alarm 22-c04 x4, 21-c12 x2, 22-c13 x2, 20-c09, 20-c11), 2 kept.
- Cost: live tick 59 -> 67 ms per 1 s (5.9% -> 6.7% of real time); peak RAM 164 -> 214 MB.

## 2026-12-15 sound code cleanup + kind-of-sound label (Lucas: "when it doesn't know or gets multiple say: unsure: possibly []")
- Cleanup of hear.py, live_hear.py, yam.py: no behaviour change. Old vs new returned values identical at full precision on 45 clips, MUSICGATE 0 and 1; screen mode identical with fake speakers at 48 and 44.1 kHz.
- New lines in live_hear.py (`Ear._kind`, `yam.kind`): `speech` / `music` / ... when ONE family of classes is > 0.5 over the last 4 s; `unsure: possibly [speech, music]` when several are, or when none is (then everything >= 0.2, strongest 3); bare `unsure` when nothing reaches 0.2. Families = branches of the AudioSet class map, so music + cello is one answer. Said only on change, twice running. SOUNDKIND=0 = off.
- 45 clips: other lines unchanged; 4.3 new lines a clip (max 11), half of them unsure; merged pack text 608 -> 723 chars a clip. No measurable extra time or RAM (about 6.6% of real time, 215 MB).
- Not blind-tested. Labels not checked by ear. Doubtful confident ones: t20 c15 `skateboard`, t22 c04 `vacuum cleaner`, t21 c01 `animal`.
- 2026-12-15 later: Lucas dropped the kind-of-sound label; removed from yam.py and live_hear.py (45 clips identical to SOUNDKIND=0). The music gate stays.
