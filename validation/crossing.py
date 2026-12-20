"""Exact check of the frozen-other-codes identity in (7.14), independent of trial endpoints."""
from fractions import Fraction as F
from itertools import product


def levels(g, phase, vel, jump, h, R):
    # Lower code zero. Each surviving interval carries its own next read point.
    # Operate in threshold fraction U, not in the translated coordinate of the proof.
    parts = [(F(0), F(1), g*phase)]
    for _ in range(R):
        nxt = []
        upper = F(0)
        for left, right, y in parts:
            assert 0<y<g
            cut = max(left, min(right, y/g))
            if cut > left:
                upper += cut-left
                nxt.append((left, cut, y-h*(vel+jump)/R))
            if cut < right:
                nxt.append((cut, right, y-h*vel/R))
        parts = nxt
        yield g*upper


count=cases=0
signs=set()
for g,phase,v0,jump,R in product([F(1,3),F(1),F(7,4)],
                                [F(1,7),F(1,2),F(4,5)],
                                [F(-2),F(-1),F(-1,4),F(0),F(2,7)],
                                [F(1,2),F(1),F(3,2)], [1,2,3,4,7,13,32]):
    h = F(1,128)
    v1 = v0+jump
    signs.add((int(v0>0)-int(v0<0),int(v1>0)-int(v1<0)))
    omega = max(v1,0)-max(-v0,0)
    values = list(levels(g,phase,v0,jump,h,R))
    for l,q in enumerate(values):
        assert q==g*phase-l*h*omega/R
        count+=1
    assert (sum(values)-R*g*phase)*h/R == -h*(h-h/R)*omega/2
    cases+=1
print('blocks',cases,'code expectations',count,'velocity signs',sorted(signs))
