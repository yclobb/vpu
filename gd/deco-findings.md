# GD deco findings (Lucas teaching me deco). READ THIS FIRST after any compaction.
Started 2026-12-13 (sprite library), restarted 2026-12-27 with And Ever. Lucas's words are quoted; my guesses are marked GUESS.

## Lucas's rules (verbatim, in order taught)
1. "if it has no texture and it looks like a smooth rectangle, its probably just a smooth rectangle obj [warped white square with col]"
2. Creators "frequently warp rotate and resize obj" (12-13); EVERYTHING on screen is an object, even fades, fog, boundaries
   (gradient/glow sprites or shader/effect triggers) - name them, never "an effect".
3. Detail vs speed: "more detail always better but when playing at high speeds your eye cant register it and detail good but at the
   cost of fps, and more obj = some ppl cant play cos of bad device".
4. "it has too look like something either way like its no good if its fast and sparase detail but doesnt look like shit anyway".
5. Object budget: "29k is VERY good for that quality. usually maybe 100k hence the optimization. for lpatop playeres we dont relaly
   care but for mobile ppl".
6. "the obj density is approx the same but the obj per structure is less cos fast" -> at speed the screen holds about as many objects,
   but each structure is built from fewer of them.
7. Every object costs the same: "no an obj cost always same. realistic use more obj than glow. so it looks like realistic has no
   detail but more a matter of eye" + "imagine its like abstract art vs realistic painitng. which one cost more strokes. yet for same
   amount of strokes abstract can look more 'detailed' than realistic". Glow = abstract (looks detailed for few objects),
   realistic = realistic painting (many objects, can still read calm). "thats why glow can have more".
8b. Lucas 12-27: "the most best analogy i can think of is glow is more like architecture" / "more like neo classical / or romantic /
   or gothic". My answer (opinion from Kyouki+Spectre only): GOTHIC - light as building material (glow through edges, light pillars
   like clerestory windows), ornament from one small repeated unit (nested outlines = tracery), vertical/spiky silhouettes. Realistic
   (And Ever) = painting where strokes vanish; glow = architecture where the frame stays visible. Awaiting his verdict.
8. Glow levels: "obj are more straight forward to recognize".
9. Cheap texture: "lots of obj ... used at differing opacity for cheap texture u can mix and match urself".
I got rule 7 wrong 3 times (said cost didn't matter for glow, then that objects differ in cost). Restate before saving.

## And Ever (galofuf, level ID 97493518) = the agreed masterpiece
- Level data: in Lucas's save CCGameManager.dat (xor 11 -> urlsafe base64 -> gzip; GLM entry with k2 "And Ever", k4 = level string).
  Decoded copy (scratchpad, may be cleared): andever.txt. 29,853 objects, 381 IDs. Top IDs: 1472 x2322, 1888 x2213, 901 x1320 (move
  triggers), 1679 x1191, 1645 x907; 1007 alpha x484, 1006 pulse x397, 1346 rotate x284 (trigger IDs from memory).
- Keys: 1 id, 2 x, 3 y, 128/129 scaleX/Y (24,981 objects), 6 rotation. Only 103 objects scaled unevenly, no skew (131/132) ->
  And Ever rarely stretches unevenly; scales evenly, often big (211 up to 50x).
- Speed density (deco per 100 units, speed-portal IDs 200/201/202/203 VERIFIED = boost_01..04 in objframes (1334 see table)): 0.5x 51 | 1x 100 | 2x 84 |
  3x 74 | 4x 70. Fast sections = 64% of the level. Read with rule 6: per-screen density is roughly kept; per-structure count drops.
- 57% scene (frame: Pictures/And Ever deco/57pct.png + numbered): main architecture = 2.2 stone block set, pixel-matched to Lucas's
  editor tiles: blockDesign05_01-04 (rock/blob stone), blockDesign06_01-04 (bricks), blockDesign03_04 (cracked), scaled big,
  recoloured. Green moss = d_sign_paint_03 (paint-splat: 1 big + 1 small dot) tinted green. Spiral = d_spiral_01-04.
- Editor positions != screen positions: section at y 700-1550, and 1,320 move triggers relocate deco.

## And Ever GROUND TRUTH (12-27, objframes.tsv written by the local mod at 14:46; full table gd/andever_ids.tsv)
- 211 = lightsquare_01_05 (smooth light square; rule 1's "warped white square"), 223 objects. 1472 = block013_detail_02 (2322).
  1679/1665/1672/1677/1669 = block013_light_*; 1645/1631/1642/1646 = block013_edge_*. block013 family = 8,918 objects = the core
  architecture set (2.1 "edge/light/detail" blocks), NOT the blockDesign stone set.
- CORRECTION: blockDesign05 appears 0 times (my 57% pixel match to it was WRONG); blockDesign06 (bricks) 105, blockDesign03 348,
  blockDesign02 321. Pixel matching to editor tiles found the right look-alike, not the object actually used.
- Cheap texture confirmed: d_sign_paint_02 x776 + _03 x335 (paint dots), d_small_ball_01 x379, d_grass/flower/grassArt ~1,400,
  gridLine04/02 ~550, d_gradient_c_06 x237, d_scaleFadeRing_03 x248, persp_outline_* ~1,700 (perspective outlines).
- 1888/1886/1887 = "emptyFrame" (2,352 objects!) - not a sprite; ASK LUCAS what these are.
- Triggers: move 901 x1320, alpha 1007 x484, pulse 1006 x397, rotate 1346 x284, start pos 914 x540 (!).

## Glow levels (Lucas's list: Kyouki, Spectre, Menace, Black Blizzard, Prismatic Haze, WaveBreaker)
- Kyouki (watched ~0:00-0:40 live, GUESSES): blocks = dark fill + thin bright outline + edge glow so shapes read in the dark; floor =
  black thorn silhouettes over a glow gradient rising from the bottom; colour triggers flip the palette ~every 1 s (purple > blue >
  cyan > green > magenta) while the deco style stays the same.
- Kyouki end screen: black spiky silhouette in front of one big orange glow (backlit shapes, very few objects).
- Spectre (watched 0:00-~1:20 live, GUESSES unless matched): each part = one colour + one shape family: lime/yellow + pink with
  round flower/gear sprites and thorn rows filling every gap; green triangle-shard maze with outlined blocks; yellow/orange part
  with equaliser bars pulsing to the music (pulse/scale triggers, GUESS); purple machine part = big gears + thin circuit lines
  (lines lead the eye along the route) + outlined squares. GEAR MATCH (by eye, outline style + inner ring + hub): closest
  blackCogwheel_02/_03 (GJ_GameSheet, outlined; whether it's a deco or hazard object in-game: UNSURE). Not d_cogwheel (solid).
- Spectre ~1:20-2:00 (GUESSES): colour flips every ~0.5 s on the beat (orange>pink>green>yellow>cyan>white), same trick as Kyouki;
  blocks = nested outline layers with a dimmer copy behind for depth; grey/white monochrome part; creator-name text objects mark each
  megacollab part; huge zigzag slope shards with neon edges + soft gradient fill; spiky star accents; full-height light pillars
  flashing on beats (scaled glow/beam objects + pulse, GUESS); circuit-board walls of nested thin lines; background of plain squares
  at different opacities = pixel mosaic = Lucas's cheap-texture rule 9 seen live; blocks with bright gradient fill + thick black
  border + glow. Process note: the gear match detour pushed lag to 36 s - match objects between looks only if short.
- Still to watch: rest of Spectre, Kyouki 0:40-end, Spectre, Menace, Black Blizzard, Prismatic Haze, WaveBreaker (WaveBreaker is also in Lucas's save).

## Zodiac (Lucas played it, not on his list; watched ~0:00-1:20 live, GUESSES)
- Literal architecture: castle battlements/towers built from white-outlined blocks; nested white inner outlines (like Spectre).
- Sections ~1 s each, one colour each; big diamond zigzag patterns; huge black spiky starbursts as silhouettes over bright gradient +
  light rays; perspective grid floor recurring; circuit lines with dot nodes + gears; pixel-step staircase blocks.
- 1:20-2:40: climax = many colours at once (colour COUNT used as intensity); neon skyline in outline with the bottom half black
  (deco in one strip); filled blocks with radial inner glow = loud parts, thin outlines = quiet parts; black wavy silhouette framing
  the edges like a vignette around the glowing middle (focuses the eye on the route); floating gears/rings in black space + soft
  diagonal light smears; blocks with bumpy cloud-edge outlines soften the hard glow.
- 2:40-3:00: diagonal walls tiled with a diamond pattern + bright edge lines; small white cartoon clouds as contrast pieces; giant
  angry face built from blocks (boss moment); inverted vignette (white wavy tunnel edges around black) + thin straight laser lines
  crossing the screen + big gear silhouettes on the edges.
- Pacing: black-out with only white arrows before a drop; calm sparse dark-blue part between dense parts = loud/quiet rhythm.

## WaveBreaker (watched ~0:00-1:10, GUESSES): violet crystal hexagons + gears, creator names as text; character faces built from
  blocks (monster with teeth, smiley); big white zigzag sawtooth "waves"; pastel whiteout parts. Playful/cartoon, not cathedral.
## Prismatic Haze (watched ~0:00-0:30, GUESSES): opens grey/black with ONE accent colour at a time; thin outlined blocks with small
  square windows (buildings); soft grey fog = the haze. Then a dense machine: gears, pipes, grates, riveted panels in 2-3 depth
  layers; hexagon cells + thick outlined pipe paths; faint hex/grid pattern behind at low opacity (cheap texture); background dims to
  near-black so outlines pop; whiteout + 3D creator letters at part changes.

- Prismatic Haze 0:30-end: screen filled edge to edge (circuit grid + dots + glowing lines, no empty sky); ONE global tint swapping
  every beat keeps many objects unified; ending drains to grey then black with drifting white particles (deco dissolves).
## Lucas: Ascension "took like 7 years or more" (his fact).
- 3:00-3:30: "Chapter 3: The Prelude" title (level structured like a book, chapters on screen); amber interior with arched windows,
  railings, hanging lamps; jungle of giant vines/roots wrapping sand-stone ruins (nature reclaiming the temple = the level's story);
  floating temple islands and drifting ruin pieces on pale sky (ascending, literally).
- 3:30-3:50: sunset sky + floating islands with a thin white geometric guide layer drawn over; golden celestial city flashing white
  on beats; fiery red-orange dome temple (mood darkens); then a part labelled "TO BE FINISHED" = raw layout: flat blue wave bg +
  plain white line-art blocks/arrows. Layout vs finished deco side by side in one level (useful reference for what deco adds).
## Ascension to Heaven (Blueskii & more, Top 1 preview; Lucas played it; GUESSES): REALISTIC/painterly, the opposite of glow:
  pastel pink-gold sky, floating islands, rose window, misty mountains in layers; Ionic columns, stone ledges with vines, angel
  statues, a big chain; cloud fog in FRONT and behind; aerial perspective (far things fade into the haze). Playable blocks blend
  into scenery. Title in blackletter with wings. Literal neo-classical architecture -> glow felt gothic, this one is classical.

- Ascension 0:40-1:50: blue-grey broken temple + hanging lanterns + mossy rocks; dark out-of-focus grass in the foreground = depth;
  the wave trail is the only hard white line so the route still reads; warm gold interior with god-ray shafts through columns; a
  painted still landscape held ~4 s after a whiteout as a breather; sun-drenched domed temples, a giant golden statue. Each part is a
  different PLACE with its own light (journey); the glow levels were one building with colour swaps.

- Ascension 1:50-3:00: cartoon meadow with low-poly trees; dark gothic cathedral interior (pointed arches, ornate golden spikes,
  light flashing on beats) - gothic too, painted not neon; snowy white palace on a cloud sea, ivy over white stone with dark cypress
  silhouettes in front (dark accents give white-on-white contrast); blown-out gold ruins with dark foreground pillars rushing past
  (parallax = speed, bloom = main effect); teal+gold sunken city layered at 3-4 depths with mist; hazards (gold saw-gears) match the
  architecture's material (same mechanism as Path of Pain's saws); dim green temple -> bright cartoon sky: light change = new chapter.

## Zodiac vs Spectre (Lucas: "would u say that zodiac looks older than spectre" / "spectre is actually the sequal")
- My answer: yes. Zodiac (2.1 era, video 7y old - corrected, sidebar 'Zodiac | Full Showcase 7y ago') = hard white outlines, flat solid colours, block-grid shapes, glow as a halo.
  Spectre (2.2, video 2y old) = same nested-outline idea refined + soft gradients, full-height light pillars, blur, colour washes,
  pixel-mosaic opacity texture. Sequel keeps the vocabulary, adds softness/light. Style vs era not separated (one pair only).

## Flamewall (UNarwall & more; autoplayed after Ascension; watched ~0:00-0:40) - warm palette only (black/orange/red), fire sprites
  along the floor, orange circuit lines, small round ornaments. MATCHED BY EYE (frame 15:22:37, sheets flame.png/flame2.png):
  red ring = ring_02 (red jump orb, gameplay); dashed white ring + dot = dropRing_01 (black orb), recoloured. UNMATCHED: white
  spiky ring with curved hook teeth + red centre (not sawblade_01-03, which have straight spikes; maybe blade_b_* - check);
  dark spiky star in the background (dimmed sawblade? GUESS). Lesson: many "glow" circles are gameplay orbs, not deco.

## FLAMEWALL PREDICTIONS (written 12-27 15:3x BEFORE seeing its level data; score them when GD saves it on close)
- Gameplay: ring_02 (red orb) + dropRing_01 (black orb) present - matched by eye, expect YES.
- Gears: d_cogwheel_* and/or blackCogwheel_* used many times (dark gear silhouettes everywhere).
- Stars: blade_03 (4-point) and d_spikewheel_02 (3-blade) as deco.
- Glow/fire: lightsquare_* + d_gradient_* for the fire glow; fire from fireball_* or animated fire sprites (unsure which).
- Arrows: d_arrow_01-03 for the chevrons. Lines: gridLine*/blockOutline* for the circuit lines.
- Architecture: block013-style edge/light pieces like And Ever (guess, 50/50).

## ASKED LUCAS (12-27, Pictures/Flamewall deco/ask1.png, frame 15:23:50): 1 cyan 3-blade spinner (guess d_spikewheel_02),
  2 dark 4-point star (guess blade_03), 3 four-spoke gear (guess d_cogwheel_02), 4 small 4-point star (= 2?), + curved-hook-teeth
  white saw with red centre (no match). Lucas's rule: "if you dont know what obj circle and ask me".
## LUCAS ANSWERED (12-27, editor screenshots): Flamewall objects 1 (3-blade) and 2/4 (4-point star) are the editor's rotating
  deco row (gears / gear rings / 4-point star / 3-blade / 2-blade). Technique, his words: "its just that shape with black as main col
  and black + blending [transparent] for detail" -> black base silhouette, detail colour set to BLENDING (additive) so it glows.
  Names via objframes: 3-blade = d_spikewheel_02 (ID 155, my guess RIGHT); 4-point star = d_spikewheel_01 (ID 154; my blade_03
  guess WRONG); 2-blade = d_spikewheel_03 (156); gears = d_cogwheel_01/02/03/04 (85/86/87/97). (IDs from sprite match to the
  editor icons; editor tab -> ID not directly confirmed.)
## ASK 2 (Pictures/Flamewall deco/ask2.jpg) my guesses: 1 black spiky saw with white glow = sawblade_01/02 black (hazard 1705/1706?);
  2 yellow diamond prism = ?; 3 scalloped dark border = d_cloud_01/02 tinted dark; 4 nested-diamond tile = ? (block pattern);
  5 X of 4 arrows round a ring = darkblade_02/03 (397-399); 6 crossed lattice panel = ?; 7 orange claw/flame = ?;
  8 12-spoke wheel = d_cartwheel_01 (180). Also d_artCloud_02 = the small orange cloud (scene 21), fairly sure.
## FLAMEWALL COVERAGE (honest): 47 samples = sharpest frame per 8 s of the 627-frame bank; inspected closely: 12 (#2,5,8,11,13,15,
  17,21,25,27,30,33); the other 35 only as thumbnails; frames between samples not checked. Batch 2 (#5,11,13,17,27,33) by eye:
  green double chevron = speed portal 202 (boost_03, gameplay); cyan half-domes = jump pads (gameplay); chains = chain_01 (41) /
  d_chain_* (guess which); yellow 5-hole gear = d_cogwheel_01 (85); curved-teeth saw again (#11) still unknown; orange swirl rings
  (#17) unknown; window grates (#11) unknown.
## LUCAS ANSWERED ASK 2 (12-27): MOST "OBJECTS" ARE COMPOSITES (stacked/layered primitives). "is stacked again are u even matcghi"
  1 = multi-layered saw: a black orb + a fully black saw + 3 layers of the big transparent saw. 2 = low-opacity spikes + the 3D frame
  obj. 3 = particle obj remnants. 4 = rectangle + small transparent ground spike + small saw. 5 = literally one object (match it).
  6 = lines + circle objs. 7 = the spiky flat ground-spikes thing, rotated. 8 = stacked again.
  RULE (root cause of my misses): never match a whole object to one sprite; split it into layers (silhouette, outline, transparent
  copies, centre) and match each layer. Ask only for layers that don't match.
## LAYER MATCHES (12-27, done after Lucas's "are u even matching"):
- 5 = block002 (IDs 485-491, the classic X+diamond block): black base + yellow COLOUR layer, rotated 45. Found by gd/tools/silmatch.py
  (silhouette search over all 5,039 sprites, 0.81) after name search failed; checked by rendering base+colour in gold = same look.
- 8: SUPERSEDED by the CORRECTED line below (I counted sprite quarters as objects).
- 8 CORRECTED (Lucas 99%: "literally 1 obj with a black outline color and then the wheel thingy is a seperate obj"): outer = blade_01
  (IDs 186/740; sprite is a QUARTER that GD mirrors 4x into one 12-point star with inner ring) - yellow base, black detail colour =
  outline; wheel = d_cartwheel_01 (ID 180) = ONE object (its sprite is also a quarter; my "four objects" was wrong - GD draws one
  object from a quarter sprite). Recombination check (recomb8.png): 12-point star + 12-spoke wheel + centre circle reproduce the
  frame's structure (my fill leaked through outline gaps; colours approximate).
- 4's small saw (frame 15-27-03.9, ~35 px, blurry): ~16 teeth, 8 triangular holes, hub; closest d_cogwheel_01 (85) - NOT confirmed.
- Bank frames are 2240x1339 (2x the live preview): crop the video at y 234-1100, x 24-1566.
## RULE: SPRITE != OBJECT (root cause of the item-8 miscount): one object (one ID) can draw several sprites - a quarter mirrored 4x
  (d_cartwheel_01, blade_01), base + _color + _glow layers. Count objects by ID (objframes.tsv), never by sprite pieces.
## FRAME BANK: footage/decoframes/ (vl/keepframes.sh copies live/big every 5 s; full-size, 2/s; started 15:24 on Flamewall).

## TO MATCH (only when the video is paused/ended, never mid-watch: a match detour = 36 s gap in a 10 s buffer)
- Spectre: light pillars (beam sprite?), spiky star accents (bladeTrap/spikewheel?), lime flower/gear shapes, zigzag slope shards.
- Kyouki: edge-glow strips on blocks, bottom glow gradient.

## Tools and methods that worked
- Sprite library: vpu/footage/gdtex (5,039 sprites from local GD sheets; RobTop's art, never share); catalogue footage/gdcat.
- Matching editor tiles: crop tile, composite sprite alpha on light grey, 40x40 grey normalised correlation (0.52-0.70 top), then
  side-by-side by eye. Shape search: OpenCV connected components (e.g. 2 blobs, big + small).
- Object table: local Workshop mod src/objtable.cpp writes GD's own ID -> sprite frame (ObjectToolbox::intKeyToFrame) to
  geode/config/local.png-icon/objframes.tsv at the next GD main menu (once). Then: map And Ever's IDs to sprites, count the stone set.
- Live watch: vl/live.py screen 3600 (writes footage/live/now.png, vl.txt), vl/bubble.py 3600 (thought.txt, click-through, no focus),
  sh think.sh "HH:MM:SS" "thought" + Read now.png in ONE step; next.sh waits for new scenes. Lucas drives YouTube; I only watch.
- Fixed-scale template matching on gameplay frames failed (12/12 false). Old log: vpu/gd/decomap.md.

## Open questions
- What are IDs 1472 / 1888 / 211 (wait for objframes.tsv)?
- How does And Ever make flat bars if it barely stretches? (rectangle-shaped objects or stacked squares - GUESS)
- The red spiked ring and orange swirl at 57% (portal/orb? GUESS).

## MY FIRST BLOCK DESIGNS (12-27, Lucas: "make one... compare to other level, if its shit retry")
Tools: gd/tools/gdrender.py (renders GD objects with RobTop HD sprites + plist offsets, base/detail colour, glow, additive, quad mirroring;
checked: reproduces item 8 exactly), gd/tools/masses.py (grid polygons -> fill blocks/slopes + edge lines; thorns, contour, debris),
gd/design/design1-4.py, compare.py (side by side with a Flamewall frame), metrics.py (dark/mid/bright, edge density, % cells with detail).
- v1 (469 obj): corridor + sparse deco, 3 unrelated hues. edges .038 / detail cells 54% vs ref .11-.13 / 87-94%.
- v2: one hue ramp, 5 depth layers, thorny silhouettes, repeated motifs -> looked better but detail cells FELL to 37% (big smooth masses).
- v3 (890 obj): detail inside dark masses (inset contours, debris), denser bg, bright staircase route, lanterns -> .064 / 67%.
- v4 (925 obj): per-block detail variety, diagonal light bands -> .066 / 68%. Still ~half the reference's detail density.
WHAT WAS WRONG (causes, in order found): empty space; unrelated hues instead of a value ramp; slabs instead of built structures;
no lit atmosphere; one-off elements instead of repeated motifs; identical pasted blocks. Still open: suns hollow (which obj fills the star?),
bg layers too faint to add detail, dark area 37% vs ref 26%.
- v5 (928 obj, after design-lessons sec.3 checklist): deleted hollow star outlines, broke flat floors, route = 3 uneven ledges + 2 orbs (jump->orb->jump). .059 / 68%. Still half the reference's detail density.
- Lucas 12-27: "does it make sense or is it just random shit". My audit of v5: mostly random. Bright blocks float unrooted, suns/diamonds/dots/framed rects placed by random() or eyeballed spots, lantern chains barely visible, orb reachability never measured. Flamewall: every piece attached to/explained by another (hanging from chains, sitting on structures, aligned to pillars), route = the structure. RULE: placement must follow a reason (support, route, alignment); random() only for texture jitter.
## WIRED (12-27, Lucas: "rebuild it then make your own style") - gd/design/wired/
- Physics (2 sources agree: Open-GD/OpenGD PlayerObject.h/.cpp + opstic/gdclone cube.rs): gravity 0.958199, jump & yellow orb 11.180032
  per frame, step x0.9, x = 5.77*60*0.9 = 311.6 u/s (= the community 10.386 blocks/s), fall cap 15. gd/tools/cubesim.py: apex 60 u, length 133 u.
- Route FIRST, searched in the sim: floor -> chip A -> jump + yellow orb over 4 spikes -> chip B -> drop. Input windows 125/144/144 ms
  (first try had 39 ms -> narrowed pit 1).
- Style rules (each placement has a reason): a core powers everything; bright copper traces with signal pulses run core -> every interactive
  object; standable tops = cyan "powered" line (not spike pits); other edges = copper + chip pins; masses = circuit boards (dense dead wiring,
  chip packages, vias); hanging chips only from the ceiling; dead circuits on the grid in the air; spikes = the only white things.
- Measured: detail cells 96% (ref 87-94%), edges .094 (ref .11-.13), bright 2.7% (ref 14-37%) -> darker/quieter than glow refs by design.
- Lucas 12-27: "those stats mean nothing" / "it needs to look good". Metrics are not the judge; his eye is. Look pass: thin lines on near-black read as a schematic -> added lit bg gradient (violet->warm), distant blurred lights, rim light in masses, bigger core with pins, route chips as bright copper IC packages with black detail. Deleted stretched d_gradient hazes (hard rectangle edges).
- Lucas 12-27: "what style is this supposed to be" / "ur using like 3 different objects ... make glow style". Root: I treated a theme (circuit) as a style and drew with 3 objects (square, line, circle). Flamewall vocabulary by eye ~15 types (black thorny masses + rocks, glow blocks with black detail, outlined black triangles, framed squares, glow bars, brick pillars, beams, cogwheels, suns, diamonds, dots, pixels, chains). glow/glow2.py: 19 types, magenta ramp, outline on the STRUCTURE's outer edge (per-cell outlines = checkerboard), bright mid bg so black and bright both pop.
- EVAL glow2 vs Flamewall (12-27, Lucas asked to look and evaluate): worse on composition (flat lid+floor vs diagonal bands), structures (3 slabs vs stacked small detailed pieces), glow (thin vs halo on everything bright), bg (empty vs packed bright layer), value range (no bright top), suns (stickers vs filled focal), detail scale. Holds: thorny black masses, outer-edge outlines, role split. Mechanisms: diagonals = motion at speed; small stacked pieces = detail readable at speed (Lucas: obj per structure low, density same); bright bg layer = depth/place; bright top end = focal pop.
- LUCAS'S METHOD (12-27, verbatim): "what i every time i do i make the outline of the structure first then fill it in". The outline (silhouette) is DESIGNED first, then the inside is filled. My versions did the reverse (blocks first, outline generated around them).
  Lucas (fill, verbatim): "the outline. the baseblocks i do nothing or i use a low opacity fill that is near black". => structure = glowing outline carrying the shape; interior empty or near-black low-opacity. My bright solid fills (glow2 pink slabs) were the opposite.
- paint/paint.py (12-27): painter order, 0 random(): stage1 value masses (2 diagonal bands + rising beam + sun light), thumbnail check failed first (flat field) -> fixed before stage 2; stage2 outlines first, near-black interiors, hot rims; stage3 detail with reasons (inner trim, aligned windows, thorns on lit edges only, filled sun, diamonds on the simulated arc). Renderer fix: line glow sprites centred. Deleted: off-slope silhouette, stretched rim hack.
- Lucas 12-27: "why arent the positions on whole numbers": 30/488 fractional, all from my maths (shapely mitre insets, trig thorn placement, float sim path). Fixed at source: grid inset for 0/45/90 polygons (edges move whole units -> whole corners), thorns stepped per block, diamonds snapped. Now 0/490 fractional. Rule: compute positions on the grid, never round after (rounding bends 45-degree lines).
- Lucas 12-27: "why are you treating this like a platformer" / "look for any glow deco that looks like yours... you will find there is none". Checked 9 glow scenes (Flamewall sections + the other glow video frames in the bank) vs mine: NONE looks like it. Glow screens: full top to bottom with structures (towers hanging and rising), dark bg with the colour coming from glowing objects, many small trims, gears, particles, light streaks, gameplay objects everywhere. Mine: a flat bright bg field, a big sun disc, one huge black beam, 3 boxes = a minimalist poster / platformer room. Root: I imported Nodelessness platformer rules (route-first rooms, rooted masses, Path of Pain arches) into GD deco; GD glow deco is decoration around a fast path, never a room.
- 12-27 glow-v1 (gl/gl.py, staged 1-2-3, no random): dark bg, colour from rims, ceiling structures in a fixed banner/stepped/T rhythm with lit framed cores, dim bg towers, streaks, gears, chains, path particles. Bug found: mass() fill drew black edge lines that cut the rims into dashes -> mass(line=None) fill-only option. Self-eval vs 4 glow frames: closer (dark, full top), still sparse in the lower half, structures too big/uniform, few lit pieces, no particles density.
- 12-27 Lucas: "why is there random spikes floating in the sky": tower() placed spike_01 22 units BEYOND each tip (a gap by construction), and the tip was already a point. Deleted. Rule: deco attaches to a structure (touches its edge) or it reads as floating junk; check every offset placement for a gap.
- 12-27 Lucas's glow refs (Downloads images(2)/(3)/(4).jpg, download(3).jpg = THE reference): pure black bg, light only from objects; each block = 2-4 NESTED concentric glowing frames fading inward to a black core (+ small bright inner square), triangles nested the same way, soft bloom spilling into the black, one hue per structure, structures stacked (towers of blocks + triangle caps). Mine (fw.png, Flamewall attempt) vs them: funky - flat orange fills everywhere, single thin outlines, no nesting, no darkness. I had dropped his own rule 'glow = black cores, light in the outline' when I chased Flamewall's orange.
- 12-27 LEVEL DATA (Lucas: "download levels and see what objects they use"): boomlings getGJLevels21 + downloadGJLevel22 (secret Wmfd2893gb7, UA empty), raw files + parser in gd/levels/ (LOCAL ONLY, creators' work). Flamewall 126242564 (413,736 obj, 698 types), Kyouki 86018142, Spectre 110815379, Menace 107805281, Black Blizzard 34057654, Prismatic Haze 59899374, WaveBreaker 56779294. Deco share: gradients 20-34% + thin lines (persp_outline, blockOutline, gridLine) 19-28% + flat fills (lightsquare_01_05_color is #1 or #2 everywhere) 10-24% + lighttriangle_01_04 + small balls (particles) + colorSpike/fakeSpike + whiteBlock. Menace is the outlier (fills/particles/fire). lightsquare_02_01 (my nested frame) is NOT in any top list: real glow = flat fills + gradient falloff + thin lines, built up by hand, 100s of types.
- 12-27 Lucas: "are you just spamming glow without investigating what actually works" - yes: after one Flamewall structure I tuned rings/opacities by eye. Then rendered real glow data (gd/levels/render_slice.py: start colours + colour triggers before x, HSV, blending drawn UNDER normal objects per layer, default layer between B1/T1; misses pulse/alpha/spawn colours). Prismatic Haze pillar recipe (51 obj): ADD dark-blue d_gradient_01 per cell (light from one side) -> BLACK gradients op .75 = shadows on edges/corners -> ADD lightsquare_02_05 grid -> translucent black square_05 OVER the light + thin blockOutline -> faint grey ADD d_gradient_c highlights at top edges + diagonal cone under tips -> big black d_gradient_c_01 x2 vignettes on top. Lifted modules (design/neon/modules.py) reproduce it; stacking chunks seams (edge effects belong only on the outer perimeter). Prismatic Haze = moody glow; download(3) = bright nested-neon glow: different style, recipe still unknown.
- 12-27 download(3) matched BY EYE from a 3x zoom (Lucas: "can u not tell by matching its so easy"): nested frames = blockOutline_02 lines (open bottom) + 45-deg corner connectors blockOutline_14 (tunnel/3D frame look); inward d_gradient_b_06 strips at LOW op (.5/.25/.15) so interiors stay dark; centre = lightsquare_03_05_color pyramid bevel; triangles = colorSpike_01 x3 nested BOTTOM-ALIGNED + small filled pink d_ball_08 core; gate = bright top bar + additive centre column; one black d_gradient_06 on the TOP layer anchored at y=0 (its ink is the bottom 13 of 21 units). design/neon/neon.py. Bugs: spike_01 is black-filled (use gdh_spike_01/colorSpike for outline-only), invis_spike is faint by design, per-block fades got covered by later pieces.
- 12-27 Lucas: "still doesnt look clean... obsession with irregular positions, overlapping blocks... 8 different objects instead of 1". Rebuilt (design/neon/clean.py) with asserts: every x/y on a 7.5/15-unit grid, structure rects never overlap, frames = ONE edge-piece type (lightsquare_02_02, unscaled so every line has the same weight; scaling an outline object thickens it), nested at exact 15-u insets, one fill per nest level stepping darker inward (banded light). 67 objects, 5 types.
- 12-27 WATCHED 19 levels headless (levels/fetch.py + watch.py, sheets in levels/watch/). Grid stats (levels/gridstats.py): old clean glow (Ultra Paracosm 80% on half-block grid, 2% scaled; Sonic Wave 60%/1%) vs modern detail (Kenos 2%/49%, Spectre 4%/52%, Flamewall 6%/38%). Modern positions are whole units aligned by EDGES (x mod 30 = 0/2/9/10), not centres. Ultra Paracosm x500-950 = nearest to Lucas's neon refs: glow = UNSCALED d_gradient_01 / d_gradient_c_01 ONE PER CELL rotated +-90 along column edges on 3 channels (15/16/17); outlines = unscaled blockOutline_02/05 tiled per cell; block003_part01/02/03 cores; persp_outline_02 for 3D sides. => answer to scaled-vs-tiled: tile one unscaled piece per cell.
- 12-27 CLASSIC GLOW (Glow Surface 5356370, featured): 0% of objects scaled, rotations only 0/+-45/+-90. One structure = 2x2 solid block + diamond wings; halo = UNSCALED d_gradient_01/d_gradient_02 one per cell, butted edge to edge, rotated to follow the silhouette (45 on the wings), facing outward; outlines blockOutline_14 + lightsquare_01_02; the motif repeats on an exact grid, filler = identical hexagons. 309 objs / 20 kinds per 600 u. Clean = exact repetition + one unscaled piece per cell + halo hugging the outline. levels/watch/gs_z.png.
- 12-27 EXTREMES (Lucas: "try Darkened and Niwa" / "the extremes"): DARKENED 66085306 + niwa 87425029, both purple glow. Darkened x5300 = Lucas's ref motifs. Recipe of ONE nested-square cell: square_g_05 dark block (L-1 z-60) + d_gradient_c_01 glow (L7) + THREE CONCENTRIC copies of ONE outline object (invis_square_01 sc .8, invis_square_01_small sc .8, invis_square_01 sc .6) all centred EXACTLY on the cell centre (x5355,y227.5), on a bright channel. Bright cell edges = UNSCALED d_gradient_01 one per cell rotated to each edge (z-10); 3D sides = persp_outline_01/03 unscaled; small spike trims colorSpike_04 sc .5 in exact 7.5-u steps. Nested triangle cell = lighttriangle_01_02_color + invis_spike_04 sc .8. RULE: big structures = tiled unscaled pieces; small nested motifs inside one cell = concentric scaled copies of ONE object, same centre. Both levels 48-62% scaled overall (scale is used, but always concentric/centred, never drifting). levels/watch/dk_nw.png.
- 12-27 BLOCK SET (Lucas: "its 1 block... joint or corner block... more square objects... i said a block design"). GD ships auto-tile families: lightsquare_0N_01 frame/_02 edge/_03 corner L/_04 inner dot/_06 end cap/_07 two sides; blockOutlineThick(+b)_02/_03 = edge band MITRED one/both ends, _08 plain, _04 inner corner; blockOutline_02 = thin line through the cell CENTRE (tile along the outline for unscaled inset rings); blockOutlineOuter1-3 = outer corner pieces. design/blockset/blockset.py: each block = cell mask; band piece picked from neighbours (mitre where the edge ends), rings at inset 30/45 meeting the Darkened corner JOINT blocks at convex corners (only blocks >=3x3; small ones get one 15-u ring), near-black fill, separate touching blocks. 151 objs, 8 types, all on grid (asserted).
- 12-27 Lucas "did you look at it. i think ur blind": v1 blockset failed 5 looks (boxy, flat band, rings deep inside, seams, lilac). v4 (design/blockset/blockset3.py): ONE blockOutline_02 per edge RUN per line (per-cell tiles leave seams: sprite has a 1px transparent end), 3 lines at insets 0/6/12 (whole units), one d_gradient_01 per run (sy 40/21) for inner light, frames open at bottom, shared side owned by the earlier block (no double border), gate = own block carved from the hall with an additive centre column, keep with lightsquare_03_05 bevel, two top-layer d_gradient_06 fades. 104 objs. Remaining vs ref: no 45-deg corner diagonals, blocks bigger/darker inside, thin column.
- 12-27 v5: 45-deg connectors at top corners (blockOutline_02 rot +-45, sx 12*1.414/30, centre corner+-6 = whole units); inner lines also on SHARED sides (outer line once -> no double border), but NOT along a block carved out of this one (gate) - that made 5-6 stripes. 115 objs.
- 12-27 Lucas "are you actually learning... literally a grid": v1-v5 all came from ONE foundation (cell masks, fixed 6-u insets) -> rebuilt foundation from MEASURED ref geometry (design/blockset/rectset.py): free whole-unit rectangles (hall 120x160, gate 58 wide 30 below hall top, keep 60x52, caps 54/34/30), line spacing = ~6.8% of block width (hall 8, gate 4-5, keep 4), front block cuts the back block's fill, 96 objs. Passes own diff list; small diffs: faint diagonals, pink column, lilac glow.
- 12-27 DECODE of download(3) (Lucas: "show me ur decode of the obj"): cap = invis_spike_01 (gradient fill + rim) + colorSpike_01 rim, invis_spike_03 nested, invis_spike_04 core (native 30/20/13) -> closest yet; invis_spike is NOT faint when rendered (my earlier note was wrong). Top block: invis_square_01 renders SOLID gradient -> wrong for the dark-between-frames look; likely lightsquare_02_01 frames + bevel + black gradient fading the bottom (unverified). Hall diagonals = several parallel 45-deg strokes (not one line), unresolved. Gate column: d_gradient pair too hard. Panels: Pictures/Flamewall deco/decode-download3*.png
- 12-27 centre-square search (full-size square sprites, brightness pattern vs crop): #1 d_gradient_c_03 (corner glow: bright top-left fading to bottom-right) = Lucas's 'corner glow'; bevelled flat squares block009c_01 / block009c_11 (light face, darker bottom/right bevel) = best centre candidates; lightsquare_03_05 (full pyramid) #2 but no flat face. Search trap: un-filtered normalised correlation ranks tiny edge sprites first - filter to full square sprites.
- 12-27 objects 1886/1887/1888 ('glow' objects, Lucas: 'there is a circle glow obj'): objframes maps all three to emptyFrame and no sheet or exe string names a circle-glow png, so the renderer drew NOTHING for them (niwa ~15k uses, darkened ~3.5k). Placement stats: 1886 rotated at arbitrary angles, small scales (0.4-1) = rotation-agnostic = INFERRED circle glow; 1887/1888 mostly 90-deg steps with scaleX/Y = edge/area glows (inferred). gdrender SYNTH['glow_circle_1886'] = soft radial (1-r)^2, white, tinted by colour; size is a guess. Unconfirmed by Lucas.
- 12-27 Lucas: 'stop trying to copy. use VARIED OBJ THAT MAKE SENSE (glow -> tech style square, not plain), outline NOT WHITE, blending colours'. techblock-v3: block007_* tech panels (chamfer/bolt/node variants) at 1x and 2x on near-black d_square_01 + faint lightsquare_02_05 texture; block001_06 circuit nodes at 4-cell joints; blockOutline_02 silhouette lines + glow coloured by height magenta->violet->indigo; 1886 circle glows behind the silhouette. Traps: blockOutline_16 is a DIAGONAL; uniform 1x1 cells re-create 'literally a grid' - mix 2x2 panels.
- 12-27 BLOCK DESIGN recipe from real renders (Darkened x5250, Bloodlust x5061 object counts): mid-tone fill (lightsquare_01_05_color), GLOW SURFACE = d_gradient_01 per cell under each exposed top face (sprite is bright at its BOTTOM: rot 180 for a top surface, y=top-7.5), circuit motifs from block008_topcolor_* (02 dot, 06 '=', 07/11 corners, 08/18 U, 16 bracket, 15 bar) in rhythm under the band, one focal nested cell, blockOutline_02 outline + one inset. My outline-only versions 'looked like nothing' because they lacked the glow surface + detail density.
