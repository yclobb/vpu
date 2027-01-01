# GD deco map: what objects a level uses and WHAT WAS DONE TO THEM (base sprite + transform + role)
Catalogue: ../footage/gdcat/cat_NN.png + cat.tsv (numbered tiles, base layers; local only, RobTop's art).
Advanced creators warp, rotate, resize, recolour and stack objects (Lucas 12-13): log the transform, it IS the deco technique.
EVERYTHING on screen is an object (Lucas 12-13): fades, fog, vignettes, boundaries, glow washes = gradient/glow sprites (#552-568, #1020, #1404-1439)
or blocks; full-screen effects (blur, chromatic, glitch, sepia, pixelate, shake) = shader/effect TRIGGERS (#1228-1243) and are logged too.
RULE 1 (Lucas 12-27): no texture + smooth rectangle = a white square object, warped and coloured (not a special object).
Fixed-scale outline matching (match.py) failed: 12/12 false hits on flat dark areas; not used.

Rules (design-lessons.md / references.md / lessons/reference-mechanism-not-look.md): log the MECHANISM (why it works), never a look to copy;
check the WHOLE scene (layers, palette, focal point, route readability, music sync), not only pieces; every row is MY READ (my visual
judgement is ~90% less credible than it feels) until a zoomed crop (live.py look) or Lucas confirms it: status column.

## Scenes (whole-frame, per section)
| level | time | layers (front / mid / back) | palette | focal point | route readability | music sync | why it works (mechanism) | status |
|---|---|---|---|---|---|---|---|---|
| dual-mode purple/blue | 18:20:26 | real spikes + saws / glowing node network / huge faint spikes + dark blocks | one hue per half (pink top, blue bottom), dark base, glow only on nodes and hazards | big star saw | hazards are the brightest outlined shapes; bg spikes are faint so they read as scenery | unchecked | brightness ranks importance: glow = hazard or guide, faint = depth; two halves split by hue so each mode reads separately | my read, unverified |
| megacollab ("...Lucid"?), purple part | 18:24:49 | spikes/portals / outlined square pillars with chevrons + spike-pair bow-ties at joints, diagonal light beam / castle towers with dashed lights, glow vignette at screen edges | ONE hue (purple), player icon the only near-white thing | the beam + the player | chevrons on the pillars point up (left) and down (right): they show which way gravity sends you | heavy bass, 4-6 hits/s; beam/colour swaps on flashes at :47-:48 | monochrome keeps a busy part readable; brightness kept for player + beam; arrows give gameplay info as deco; spikes ROTATED in pairs used as joint ornaments, not hazards | my read from full frame, unverified |
| megacollab, orb-sea part | 18:25:15 | orbs + small 3D cubes / dark gears carrying ? and ! (blackCogwheel #0-2 + text), big X marks, outline stars / vertical light streaks, faded chevrons | whole scene tinted one colour that cycles each beat (red-blue-green-pink-purple); orb rings keep their own colours | the big ? gear in the middle | crowded on purpose: the real orbs are the ringed ones, ? / ! / X are flat icons that can't be touched | colour cycles land on the beat (vl flashes every ~0.5 s); bass 2-3 hits/s | a 'which one is real?' theme told with symbols; one tint per beat unifies 50+ objects so the eye sorts them by shape (ring = interactable, flat icon = deco) | my read from full frame, unverified |
| megacollab, dungeon ship part | 18:25:41 | spikes, ship portal, UFO ring / ship lane framed top+bottom by repeating metal panels, brick column, cogwheels / big faint gear + bubbles | desaturated violet-grey, only portals + orbs coloured (pink, yellow) | the lane itself | lane edges are the strongest lines on screen (striped metal frames), so where you may fly reads instantly | music soft, 1 hit/s; deco calm and dim to match | built from the game's OWN block sets (block007 striped frames ~#143-153, brick ~#170+, blackCogwheel #1-2) recoloured to one dim hue: stock objects look 'designed' when recoloured to one palette and repeated in a rhythm; colour saved for things you interact with | my read from full frame; sprite families matched to catalogue by eye |
| megacollab, pastel gear part | 18:26:14 | dash orbs (arrows), tall spike-tipped pillars / floor of coloured squares stacked like an equaliser, chain of fading circles / giant gear arc across the top, bokeh | pastel squares on a dim base; whole-scene tint shifts orange -> yellow-green every ~0.5 s | the dash-orb chain | a trail of fading circles draws the route between dash orbs: the deco literally shows the path | 7-8 hits/s, 172 BPM read (fast part); tint shifts at that pace; equaliser movement NOT confirmed (2 frames, screen scrolls) | the music made visible (equaliser floor, tint per beat) + route drawn as a dotted line; one giant shape (gear arc) frames the top so the busy floor still has a calm horizon | my read from 2 full frames, equaliser motion unverified |
| megacollab, neon swap part | 18:26:31 | ship/UFO, spikes, saws / shaded Tetris-like blocks + bricks with striped edges / flat full-screen colour | fully saturated, entire palette swaps (magenta, cyan, green, purple, gold) about every 0.5 s | the colour swap itself | blocks keep the same dark outlines through every swap, so the layout reads even when every colour changes | swaps on the beat (vl: screen flashes ~0.5 s apart; 3-6 hits/s) | intensity from COLOUR CHANGE not new objects: same structure, palette swapped on the beat; outlines carry readability so colour is free to go wild | my read from now.png (small), unverified |
| megacollab, mirrored dual part | 18:26:59 | two icons, spikes, orbs / pillars, chevrons, gears / dark base | palette cycles each beat (cyan, green, gold, pink, purple, blue), then drains to greyscale for a creator tag | the centre line between the mirrored halves | whole layout AND deco mirrored across the middle: learn one half and the other reads for free | 172 BPM read, 5-6 hits/s | symmetry halves the reading load in a dual; colour drain to grey marks a hand-off between creators | my read from now.png (small), unverified |
| megacollab, lightning chevron part | 18:27:18 | spikes, orbs / lightning bolts + laser beams / huge band of chevrons streaming against the travel direction, glow wash | neon green + cyan, magenta bursts | the chevron band | band sits across the middle behind the route; route objects keep hard outlines over the glow | 5-7 hits/s, bass-heavy | a moving pattern pointing AGAINST travel multiplies perceived speed (relative motion) without touching gameplay; then a stock icon (cube face) scaled up huge becomes a set piece | my read from now.png (small), unverified |
| MINUSdry (extreme, GD 2.11-era) | 18:27:52 | spikes, orbs in a bead row, portals / outline blocks fringed with spikes, block-letter text ('MINUS DRY' in chains, 'DIE DIE'), demon faces from spiky blocks / cogwheel silhouettes | one tint per section, shifting red -> purple -> blue -> green | the bead row of orbs, the demon faces | hard by design: deco spikes and real spikes are the SAME object, so reading relies on outline glow + fixed tint | 7-8 hits/s | older style: texture comes from repeating hazards as ornament; personality from text and faces built out of blocks; tint shift per section marks progress | my read from now.png (small), unverified |

## Objects
| level | time | seen | base sprite (catalogue #) | transform | role in deco | status |
|---|---|---|---|---|---|---|
| (dual-mode level, purple/blue) | 18:20:26 | 8-point star saw | blade_02 (#7) | scaled ~1.7x, recoloured light blue, glow on, solid core circle added | hazard + focal point | my read; sprite from catalogue |
| same | 18:20:26 | 4-point shuriken saw | blade_03 (#8) | ~1.2x, same blue | hazard, smaller rhythm partner to the big saw | my read; sprite from catalogue |
| same | 18:20:26 | glowing square nodes joined by bars | (likely block/square + thin line pieces, not yet found) | recoloured pink/blue, glow, arranged as circuit/pipe network | background structure guiding the eye along the path | my read, sprite not found |
| same | 18:20:26 | big translucent spikes hanging from ceiling | spike (to find) | enlarged ~2x, low opacity, dark fill with pink outline | background depth, echoes real spikes | my read, sprite not found |

## Patterns across scenes (count = scenes where seen; my reads, unverified)
- Colour/brightness kept for what you interact with or what kills you; scenery dim, desaturated or one hue (purple pillars, dungeon, greyscale part 18:27:29, orb sea): 4
- Whole-palette swap on the beat instead of new objects; outlines stay so the layout survives the swap (neon swap, mirrored dual, V-chevrons 18:27:33, orb sea): 4
- Deco that carries gameplay info: chevrons showing gravity/direction, dotted trail drawing the route between dash orbs: 2
- Stock objects (cogwheels, block007 frames, bricks, cube face) recoloured to one palette / scaled huge = looks custom: 2
- Motion against travel direction (backwards chevron band) to feel faster: 1
- Colour drained to grey / white-out to mark a hand-off or new section (mirrored dual, Spirit Overclock white-outs): 2
- Captions as a running joke that pays off the level title (MINUSdry: 'dont get wet..' -> 'moisture is inevitable..' -> 'you are dry.. we are wet.' -> 'you dry? no way..'): 1

## Whole-level flow (levelflow.py: per 10 s, scene changes + flashes vs sound level + hits; palette order from my scene notes)
### MINUSdry (18:27:47 - 18:29:20, 93 s)
- Palette order: red -> purple -> blue -> green (+0-20 s) -> tint per beat cyan/yellow/orange/pink/violet -> lights-out grey + captions (+30 s)
  -> grey/colour strobe maze (+35-45 s) -> magenta hearts -> deep purple + gold -> lavender islands -> red alarm rooms -> black/white end card.
- Visual intensity (scene changes + flashes) peaks at +30-50 s (4 and 3 scene changes, 7 and 6 flashes); sound LEVEL peaks there too (2.2-2.5)
  but HIT RATE peaks earlier (+10-20 s, 6.2-6.6 hits/s) where the visuals were a steady blue/green maze.
  -> in this level the deco follows loudness, not note density: fast parts get one steady palette, loud parts get strobes and swaps.
- Ending: music goes quiet at +80 s, visuals calm to 0-1 flashes, then the monochrome end card: deco and music close together.
- Transitions: mostly hard cuts on a scene change (palette jumps) plus two drains to grey/dark (+30 s captions, end); no white-out wipes.
- Caveats: one level; 10-s bins; hit counts from my 2-s summary; tempo reads unreliable live; palette order is my read.

## Object IDs (side-by-side checked: crop vs catalogue tile; footage/gdtest/*_cmp.png)
| level | time | object on screen | sprite (#) | transform | status |
|---|---|---|---|---|---|
| Sunset Sandstorm (crohn44) | 18:55:42 | green circles with dotted rim, cluster of 3 | green orb ring (#742) | faded ~50%, tinted mint | likely (rim matches) |
| same | 18:55:42 | tall zigzag outlines tiled in columns | zigzag line (#718) | stretched vertically ~2x, stacked, cream colour | likely |
| same | 18:55:42 | sunburst of thin lines | thin line (#431) | dozens rotated around one centre (fan) | likely |
| same | 18:55:42 | row of pink dots | circle (#498) | small, pink, low opacity | likely (no orb ring) |
| same | 18:55:42 | tall pointed outline pillars | ? (outline rect + triangle cap? #754/#756) | | unknown (too washed out) |
| same | 18:55:42 | sandy wash over everything | gradient/glow objects (#552-568) stacked over the screen, or a colour/shader trigger | large, low opacity | to identify |
| Sunset Sandstorm, ship part | 18:56:24 | pointed pillars with 2 tall holes, up from floor + down from ceiling | drill spike (#679) | stretched ~2x vertically, cream + glow, mirrored top/bottom | likely (point, 2 holes, flared base match) |
| same | 18:56:24 | bundles of thin gentle wave lines crossing the lane | gentle wave line (#775 / #770) | many stacked + offset, thin, gold | likely |
| same | 18:56:24 | top/bottom gold boundary bars with notches | thin slab family (#408-416) | tiled along the edge | possible |
| same | 18:56:24 | circle with crosshatch | circle (#498) + grid lines (#1022-1029?) | faded cream | unsure |
| same | 18:56:24 | soft orange fog patches | gradient objects (#553 / #564 radial) | huge, low opacity, layered | likely family, exact # unsure |
| same | 18:56:24 | faded dotted rings in the lane | orb ring (#742-like) | faded, recoloured orange | likely |

| And Ever (galofuf) | 57% | flat bars of railings (#8, #14), lattice rods (#9), ledge top bar (#12) | white square (rule 1) | warped thin/long, rotated (#9), coloured | structure lines: fences, frames | (level data: only 103/24,981 objects scaled unevenly -> in And Ever probably rectangle objects/stacked squares; to confirm) |
| And Ever (galofuf) | 57% | stone slabs, pillar stones, brick ledges (#1, #3, #14) | blockDesign05_01-04, blockDesign06_01-04, blockDesign03_04 (2.2 stone set; pixel-matched to Lucas's editor tiles) | big uniform scale, recoloured | main architecture: at high speed the eye can't register extra detail, so lower detail looks the same while playing and saves FPS/objects for weak devices (Lucas) |
