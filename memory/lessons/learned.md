# lessons learned (general; each from a measured result, 2026-12-10)
- Screen overlay (HUD, counters) = edges that stay put on screen while the camera moves; learn it per video, never fix coordinates (fixed box hid 10% of real play on a HUD-less video).
- A camera cut changes the palette; a big change with the same palette is unknown motion, not a cut (fake cut cost 3/15 blind answers).
- Overlay text is best carried as image patches Claude reads (texture refs): +4 blind answers (5.5 -> 9.5/15).
- Pixel-overlap scores are gameable by big background panels; trust object-level scores and blind answers.
- Perception code stays general; genre facts go in genre/ (Lucas caught game-specific guards twice).
- Motion checks need >= 30 fps on fast scrolling video: at 10 fps the camera step (~29 px) equals the repeat spacing of tiles, so a scrolling scene looks still (aliasing). Carlos: camera check right 58-62% vs 31-33%.
- Changing overlay text (counters, %) is not static, so a static-edge overlay mask misses it; it is a spot that changes in >= 8% of frames at a fixed screen place next to the static overlay.
- Surprise looks (change the camera motion does not explain) land on the informative things: hazards, pickups, portals, the subject; ~3.5 looks/s at 10 fps on GD dev clips.
