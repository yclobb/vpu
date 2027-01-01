# The missed cut at 42 s (alternative task, done on a copy)
Cause: the random generator gave both shots the same style and colours (navy sky, grey hills). See.py calls something new only
if its colour was not nearby a moment ago; at the cut that was 2.7% of the picture (7% of the grid), and a cut needs half of it.
So the rule did what it says. Not fixed: lowering the threshold would call ordinary movement a cut.
