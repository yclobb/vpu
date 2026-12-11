"""Repair VLs built before 12-11: 'move to (x, y) D linear with state sN' -> '... with state sN D' (a bare state step
defaulted to 0.5 s and made the subject path lag behind real time). Usage: python fix_state_steps.py FILE..."""
import sys, re
R = re.compile(r"(move to \(-?\d+, -?\d+\) ([\d.]+)s linear with state s\d+)(?! [\d.]+s)")
for p in sys.argv[1:]:
    s = open(p, encoding="utf-8").read(); n = len(R.findall(s))
    open(p, "w", encoding="utf-8").write(R.sub(lambda m: f"{m[1]} {m[2]}s", s)); print(p.split("/")[-1], n, "fixed")
