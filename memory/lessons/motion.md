# motion shape library (doc "Paths"/easing; grows offline by symbolic regression on badly fitting segments)
name | usual range | note
linear | - | constant speed (scrolling, steady dash)
ease-in / ease-out / ease-in-out | - | starts/stops
back | overshoot ~10% | anticipation or overshoot
bounce | - | settles with bounces
custom x^2 from -1 to 4 | winds back 1/15 first | doc example: anticipation for free (verified in vl.py test)
