# VPU6 (2026-12-17): blurry everywhere and often, sharp where it matters
Thesis tested: training-free surprise + KR-UCT foveated search -> compact event packs vs dense frames, CPU only. Old folders untouched.
- Why VPU5 lost picture questions: things happened BETWEEN pictures (0.5 s race position, sub-second shots), not blur.
- WHERE (looks.py, bench.py), tuned test23, judged test22, share of best reward at 2/4/8 looks: hint only .359/.439/.550, KR-UCT .366/.452/.572 (+0.6+-0.9, +1.3+-0.7, +2.2+-0.8).
- WHEN (when.py, when2.py), % of moments no chosen picture resembles: 55 pictures even 27.1, after-each-event 28.1, top surprise 51.9, cover 24.1.
  Opening only half the moments: KR-UCT 25.8, no sharing 28.4, surprise order 28.5, evenly opened 26.4 (tie). At 25% evenly opened is a bit better. Scanning everything is cheap, so the pack uses cover, NOT KR-UCT.
- PACK (pack6.py, <=3000 tokens): 100-126 pictures of 160x90 + 4-14 close-ups. Missed 13.7% vs VPU5 27.1% (better 23/23); evenly spaced at the same number 15.2%. So ~90% of the gain is MORE pictures, the rest is timing.
- Close-ups seen: scoreboards, subtitles, items good; speckled pan, walls, adverts wasted.
- NOT shown: that a reader answers better. The judge measures resemblance, not readability. test22/23 are now dev clips (failures read); a claim needs new clips.

## test24 build (2026-12-18), what is really in it
Packs X = VPU6 3000 (packs_v2), Y = VPU6 1500 (packs_1500). Built with:
- REWARD=hint (close-up = blurry view also saw it new x detail the small picture lost)  [my fix, not on Gemini's list]
- GROW (close-ups extend along continuing detail, e.g. a text line)
- LINKS (event lines '-> close-up X')
- SOUND_PICKS (moments just after hit/build/DROP/quiet/silence get a picture first)
- SKIP_SHOWN ON (changed only 3 of 23 clips; should have been dropped; now off by default)
- close-up tokens scale with budget (12%)  [added mid-way, not in the agreed list]
Off plan: tested 1500 not 1000 (notes take 300-800 tokens, a 1000 pack is mostly text). Proxy checks only; the bundle is judged as one.

## test24 RESULT (138 Qs, one reader per pack, grader re-marked old answers identically = no drift)
plain 3000: 118 | VPU5 3000: 119.5 | VPU6 3000: 120 | VPU6 1500: 111.5
sound (23): plain 11, VPU5 16.5, VPU6 15, VPU6-1500 16.   not sound (115): plain 107, VPU5 103, VPU6 105, VPU6-1500 95.5
ORDER 23/20/22/19, DETAIL 22/21.5/20/18.5. VPU6 3000 - plain: +2 (+0.09 +- 0.20/clip) = tie. 1500 - plain 3000: -6.5.
Verdict: halving missed moments (27->14% by my resemblance judge) did NOT turn into better answers; detail got slightly worse (smaller pictures). Smaller pack does not match plain. Only sound still wins.
(score.py's SOUND column double-counts: halve it.)

## test25 (2026-12-18): VPU6 at 2500 (only the budget changed; skip check on like test24)
plain 3000 118 | VPU6 3000 120 | VPU6 2500 115.5 (sound 15/23, not sound 100.5/115). Grader re-marked plain and VPU6-3000 identically (no drift).
2500 - plain: -2.5 (+-5 over 23 clips, better 9 worse 11) = just outside the pre-set pass mark (within 2). 2500 - 3000: -4.5, worse on 6 clips, better on 1.
Curve: 1500 111.5 / 2500 115.5 / 3000 120. Pictures still drive the non-sound score; cutting tokens costs answers.

## Next (agreed after Gemini cross-critique, 2026-12-18)
#16 two-pass "Claude asks for close-ups" (count pass-1 images twice), #13 repeat-scene tags, #3 bursts at top surprises, #4 sound strip graph. #7 border crop measured useless here (0% dead border on 22/23). Full handover: memory projects/vpu-handover-20261218.md

## Loss audit of VPU6-3000 (test24/25 grading, 19 questions lost, 2026-12-18)
Sound 9 (8 pts): every one = the notes never contained the dip/step asked about ("loud lead" almost everywhere; e.g. 22-12 quiet at 60, 22-15 step up at 43, 22-04 bass at 15 not flagged); 22-06 note "quiet 38.9" misled the reader to 35. Plain got 5 of these 9 right from picture cues.
Pictures 10: not in pack 2 (22-11 tiles 4.0/4.67 miss the 0.5 s '6th'; 23-01 first tile 1.47, opening never shown), too small 2 (23-06 crate on switch at 64, 22-10 red shoes), readable but misread 1 (23-08 nostrils tile 68.7). Checked after the judge flagged it: 22-15 eyes (first close-up tile 3.9 already open, 4.1 mid-blink blur read as 'rolled back') = not in pack; 23-07 nose-fire shot falls between tiles 31.2 (heater) and 33.5 = not in pack (likely); 23-06 order (lit window in pillar, pixel art at 160x90) = too small; 22-02 cases (all 3 labelled tiles present 58.5/68.3/71.1) and 22-06 curling (all 4 segments present around countdowns 14/13/12/11) = misread. Totals: not in pack 4, too small 3, misread 3.
No loss traced to lighting/colour false surprise (#8). CORRECTION: tiles ARE in time order (cover() returns sorted); my 'cover order' claim was wrong.
pack6.py now writes <PACKDIR>/<clip>.times (outside the pack folder) for audits; rebuilt sheets byte-identical.

## Audit fixes (Lucas "add these checks", 2026-12-18), packs_fix, test26 running
LEVELS (levels.py): dips >= max(6 dB, 3 MAD) under the clip median for >= 0.3 s (top 5, quietest marked), level steps >= 4 dB (4 s vs 4 s, top 4), band steps >= 6 dB (top 2/band). One rule, not tuned to quiz. ~12 lines/clip.
SHOT_STARTS: forced picture 0.2 s after every cut (capped n/2, greedy by unseen screen) + first moment 0.1 s. Cuts with a picture within 0.5 s: 194 -> 291/297; first tile <= 0.13 s on all clips.
Pre-set pass marks: sound > 15/23 and total > 120 + 2. Dev clips: a pass is a first sign only.
BUG caught by reading 22-02's pack end to end (judge: tunnel vision): levels.py assumed 10 values/s, real 86.13/8 = 10.77 -> every level time 7.7% late ("80 s step" on an 80 s clip). Fixed (float rate), rebuilt, readers restarted twice (second time: test folder still held pre-fix copies). Copies now byte-checked against packs_fix.
test26 result: plain 118.5 | VPU6 120 | VPU6+fixes 124 (sound 19.5/23, not sound 104.5/115). Drift: plain re-marked 118 -> 118.5, VPU6 120 -> 120.
Pre-set marks PASSED (sound > 15, total > 122). vs VPU6 +4 (0.17 +- 0.13/clip, ~1.3 SE); vs plain +5.5 (0.24 +- 0.17, ~1.4 SE). Gains: 5 of the 9 audited sound losses, 23-01 opening (first-moment fix), 22-02 count. New losses: 5 scattered (WHEN, CHANGE x2, DETAIL, SOUND). Not-sound still below plain (104.5 vs 107.5).
CAVEAT: fixes were designed after reading these exact lost questions -> biased upward. Needs fresh clips + questions written before packs exist.

## Why pictures don't improve (2026-12-18, measured)
Plain = 40 tiles 320x180, 2990 tok all pictures. VPU = 91-119 tiles 160x90 (1/4 the pixels each), sheets only ~1700-2000 tok (rest: notes ~500-900, close-ups ~360). More moments, each far smaller -> detail losses; plain wins DETAIL.
'6th place' HUD change was never detected as an event (same colours) -> event bursts would not catch it; bursts dropped.
## test27 (running): packs_pic = fixes + BIG 0.4 (9 x 320x180 at moments of most lost detail, table 'lost' mean, spaced 40/m s) + HALO 0.25 on close-ups. Small tiles ~63 (from ~105), close-ups fewer (wider crops). Graded with PLAIN, VPU6 (X), VPU6+fixes (W).
Pre-set marks: not-sound > 106.5 and total > 126. Two-pass "ask for close-ups" = separate later test.
test27 result: plain 118.5 | VPU6 120.5 | VPU6+fixes 124 (re-mark drift: plain +0.5, VPU6 +0.5, fixes 0) | +big pictures +halo 119 (not sound 99.5). FAILED marks. COUNT 18.5 -> 12 (7 count losses: fewer small tiles, 63 vs ~105, so repeats/occurrences go missing); DETAIL 20 -> 20.5 only (+1 the red shoes). Big+halo switched OFF by default; default rebuild byte-identical to packs_fix.
Lesson: small-tile COUNT coverage is what VPU's many tiles buy; trading it for size loses more than detail gains. Two-pass (ask for close-ups) keeps the tiles and adds detail only where asked -> next picture idea.

## 2026-12-19 txt notes (txtnotes.py, RapidOCR 1.4.4 installed with Lucas's ok, 16.2 MB)
- Hits (txtchange) minus cuts (>35% of screen changed) -> events -> whole-frame OCR (tight crops misread the 22-11 badge 3/5; whole frames 5/5)
  before (2 reads) vs after (3 reads), text inside the changed box only. Numbers: any read; words: 2 of 3; multi-word OCR boxes kept as whole phrases.
  Duration = read forward (.3..64 s) until gone twice.
- All 23 clips (older version, 34.5 min): 0-14 lines per clip, ~0-80 tok, 22-12 ~245 tok (route-map dumps). 6 clips give 0 lines.
- Spot checks vs frames: 22-11 '6' at 4.0 for 0.3 s (true: 6th ~4.4-5.0); 22-03 = agility run timer (now 14.31 etc, was cut to 14);
  23-06 tutorial captions now verbatim ('YOU CAN PUSH A CRATE BY LERNING ON IT').
- Open: ticking timers give a line per event (collapse to 'timer a->b'); map/ad text dumps (22-12, 22-05) need a cap/rank;
  near-duplicate phrase variants both printed; 23-06 57.0 caption missed; lap 1/3->2/3 (22-11) missed; tuned on these clips = biased.
- Recheck after the phrase rewrite (judge caught I'd only rerun 2 of 4): 22-03 decimals still right; 22-12 phrases passed glued text past the
  12-word cap -> added an 80-char cap per line. Near-duplicate phrases ('How to Use.the How to Usethe') still open. No pack holds txt lines yet,
  so no end-to-end pack read has happened.

## test28 (2026-12-28): bursts only (BURST=1, TXT=0, packs_burst), same 23 clips/138 q, readers resumed after session cut
- Pass marks set before: U > 124 and U DETAIL >= W. Result: U 125.5 (sound 20, not sound 105.5); DETAIL U 23 vs W 20 -> PASS both.
- Drift: W re-marked 124 -> 124, plain 118 -> 118.5, X 120 -> 120.5.
- U - W = +1.5 (+0.07 +- 0.09/clip, 5 better 3 worse) = noise; U - plain = +7 (+0.30 +- 0.16, ~1.9 SE).
- COUNT fell: W 18.5 -> U 15.5 (close-ups replaced by bursts? check before next change). Tuned on these clips: needs held-out set.

## test29 noise floor (2026-12-28): the exact 124 packs (W, byte-checked) read again by 3 fresh readers, blind-graded vs the test26 W answers
- OLD 124, NEW 123 (diff -1); 8/138 answers flipped; per-clip sd 0.47 -> SE of a total difference ~2.3 points.
- COUNT alone moved 18.5 -> 16.0 on identical packs: the bursts' COUNT drop (18.5 -> 15.5) is within noise.
- Re-judged: bursts vs W +1.5 = noise; fixes vs VPU6 +4 ~1.7 SE (weak); VPU vs plain +7 ~3 SE (likely real). Rule: a change needs ~+5 (2 SE) to count.

## test30 (12-28): W + SPEECH (whisper base) + CAMERA (camera.py, moves crossing a see.py cut dropped)
Packs: v6/packs_cs (CAM=1 SPEECH=1). Pre-reader check "no clip loses small pictures vs packs_dflt" FAILED on 5 clips
(22-03 101->91, 22-06 105->102, 22-12 112->105, 22-13 99->91, 23-04 119->105) and 9 clips lost all close-ups: the text is
paid from close-ups, then pictures. Ran anyway (same-budget rule makes it unavoidable for speech-heavy clips); score.py
reports the 5 losing clips separately. Default build stays byte-identical (checked 22-02).
Result: V 124 = W 124 (sound 19.5 = 19.5; kept-pictures clips V 97.5 vs W 96.5; lost-pictures clips V 26.5 vs W 27.5). 7 answers flipped
V vs W (2 better, 3 worse by clip), all count/order/detail, none on a speech or camera question: reader noise (test29: 8 flips on reread).
Old packs re-marked identically (drift 0, PLAIN -0.5). Lesson: this quiz has no questions about what people SAY or how the CAMERA moves,
so it cannot reward those lines; Daily-Omni can (speech in all clips, camera words in captions).
Camera lines trimmed (12-28, Lucas "then do it"): object grows/shrinks + roll lines dropped (33), direction word dropped (box says it),
"+1.1s"->"+1.1", "while moving (...)"->"moving", "N screens"->"N". Cache 1694 -> 843 tok (old copy camcache_long/). Camera-only packs:
close-ups 191 -> 150 (was 139), only 23-04 loses pictures 119 -> 112 (was 105). No zoom line removed.
test31 (trimmed camera only, packs_cam): 123.5/138 vs W 124, V 124, PLAIN 117.5 (same grading pass). C-W -0.5 = noise. Old sets re-marked within 0.5.
