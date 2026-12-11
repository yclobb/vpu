"""Instance B's fix for a vl.py timeline bug, applied as a patch (vl.py itself is not edited).

BUG (vl.state_at): a step whose start time is still in the future is applied with e = 0. For `move to` and
`fade in` that is harmless, but `fade out` at e = 0 sets opacity = 1, so an object declared `opacity 0` with
`anim X at 1s { fade in }` and `anim X at 2s { fade out }` is VISIBLE before 1 s (repro in __main__).
FIX: steps that have not started are skipped (CSS fill-mode 'none' semantics); the clock still advances.
"""
import inspect

import vl

_src = inspect.getsource(vl.state_at)
_old = "            _apply(cur, st_i, e)\n"
_new = "            if local > 0:\n                _apply(cur, st_i, e)\n"
assert _src.count(_old) == 1, "vl.state_at changed; re-check the patch"
_ns = dict(vl.__dict__)
exec(compile(_src.replace(_old, _new), "vl_ext_B", "exec"), _ns)
vl.state_at = _ns["state_at"]

# BUG 2 (vl.render): shapes are drawn with ImageDraw(img, "RGBA") onto an RGBA canvas. PIL only BLENDS onto RGB
# canvases; on RGBA it writes the RGBA value as is, and .convert("RGB") then drops alpha. So `opacity` (and every
# fade) has NO visible effect: opacity 0 renders fully opaque. FIX: draw on an RGB canvas (PIL blends), return RGBA.
_rsrc = inspect.getsource(vl.render)
_r_old = 'img = Image.new("RGBA", size, background)'
_r_new = 'img = Image.new("RGB", size, tuple(background[:3]))'
assert _rsrc.count(_r_old) == 1, "vl.render changed; re-check the patch"
_rsrc = _rsrc.replace(_r_old, _r_new)
_last = _rsrc.rstrip().rsplit("\n", 1)
assert _last[1].strip() == "return img", _last[1]
_rsrc = _last[0] + "\n    return img.convert(\"RGBA\")\n"
_ns2 = dict(vl.__dict__)
_ns2["state_at"] = vl.state_at
exec(compile(_rsrc, "vl_ext_B_render", "exec"), _ns2)
vl.render = _ns2["render"]


if __name__ == "__main__":
    sc = vl.parse("box a at (0,0) size 10x10 fill #FF0000 opacity 0\n"
                  "anim a at 1s { fade in 0.01s }\nanim a at 2s { fade out 0.01s }")
    print([vl.state_at(sc, t)["a"]["opacity"] for t in (0.5, 1.5, 2.5)], "expected [0, 1, 0]")
    px = [vl.render(sc, (20, 20), t=t).convert("RGB").getpixel((5, 5)) for t in (0.5, 1.5, 2.5)]
    print(px, "expected [(0,0,0), (255,0,0), (0,0,0)]")
    half = vl.parse("box a at (0,0) size 10x10 fill #FF0000 opacity 0.5")
    print(vl.render(half, (20, 20)).convert("RGB").getpixel((5, 5)), "expected ~(127,0,0)")
