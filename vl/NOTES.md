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
