# VL spec (one page). Source of truth: Documents/vpu/vl/vl.py (parser) + design doc rev 41 "VL" section.
- Shapes: box | circle | text | line | poly | region | rig | shadow   NAME at (x, y) size WxH  [fill #RRGGBB[AA]] [stroke #C W] [opacity A] [conf N] [state S]
  `at` = top-left, y down. poly with no points = upward triangle. line runs (x,y)->(x+w,y+h); negative w/h allowed.
- Texture: fill gradient ANGLE #a #b | radial #a #b ; else `texture ref ID` -> long-term/textures/ (32x32 patch).
- Relations: A left-of|right-of|above|below|touches B [gap G] [!]   (soft by default, ! = strict, fails if unmet)
- Time: anim NAME at Ts { move to (x,y) Ds EASE | fade in/out Ds | scale ... | with state S } then ... ; loop
  camera at Ts Ds EASE { pan (dx, dy) } ; cuts = a camera jump.
- Sugar: repeat N step (dx, dy) { shape }  -> NAME0..NAME{N-1}.   palette { name #hex ... } (doc).
- Swarm (doc): group NAME swarm COUNT at P size WxH [density D] { proto }.
- Easings: linear, ease-in, ease-out, ease-in-out, back, bounce (vl.py); doc adds spring(k,c), poly(a,b), custom f(x).
