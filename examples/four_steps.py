"""Exact threshold integrals for research manuscript Table 1. Standard library only."""
import argparse
from collections import defaultdict
from fractions import Fraction as Q
from itertools import product
from math import prod

A = (Q(1, 2), Q(0), Q(0), Q(0))
UNIT_BOX = ((Q(0), Q(1)),) * 4


def matvec(v, link):
    x, y, z, w = v
    return (x + (y + z)/4 + link*w, y + (x + w)/4,
            z + (x - w)/4, w + (y - z)/4 + link*x)


def cuts(value, window):
    """Q(value,u) on the part of [0,1) still possible for this draw."""
    low, high = window
    k = value // 1
    split = value - k
    if low < split:
        yield k + 1, (low, min(split, high))
    if split < high:
        yield k, (max(low, split), high)


def block(x, arm, step, left, link, box=UNIT_BOX):
    if not left:
        yield x, prod(high - low for low, high in box)
        return
    # Here m stays at a. Reuse narrows each uniform interval until the block ends.
    ref = x if arm == "X" else A
    for event in product(*(cuts(z, window) for z, window in zip(ref, box))):
        code, subbox = zip(*event)
        v = tuple(u - a + q - z for u, a, q, z in zip(x, A, code, ref))
        state = tuple(u - step*d for u, d in zip(x, matvec(v, link)))
        yield from block(state, arm, step, left - 1, link, subbox)


def risks(arm, blocks, repeats, step, link):
    law = {A: Q(1)}
    for _ in range(blocks):
        after = defaultdict(Q)
        for x, mass in law.items():
            for y, weight in block(x, arm, step, repeats, link):
                after[y] += mass * weight
        assert sum(after.values()) == 1
        law = after
    # Both observations use precisely the same terminal law. The diagonal of M is one.
    state = extra = Q(0)
    for x, mass in law.items():
        v = tuple(u - a for u, a in zip(x, A))
        state += mass * sum(t*s for t, s in zip(v, matvec(v, link))) / 2
        extra += mass * sum((u % 1)*(1 - u % 1) for u in x) / 2
    return {"state": state, "export": state + extra}


def contrasts(n=2, tau=Q(1, 4), link=Q(0)):
    eta = tau / (2*n)
    schemes = {"B": (n, 2, eta), "L": (n, 1, 2*eta), "F": (2*n, 1, eta)}
    loss = {(arm, k): risks(arm, *args, link) for arm in "XY" for k, args in schemes.items()}
    for read in ("export", "state"):
        def delta(arm, a, b):
            return loss[arm, a][read] - loss[arm, b][read]
        rows = {}
        for a, b in ("BL", "LF", "BF"):
            dx, dy = (delta(arm, a, b) for arm in "XY")
            rows[a+b] = dx, dy, dx-dy
        assert all(s + t == u for s, t, u in zip(rows["BL"], rows["LF"], rows["BF"]))
        yield read, rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--blocks", type=int, choices=(1, 2), default=2)
    cli.add_argument("--tau", type=Q, default=Q(1, 4), help="positive duration, e.g. 1/4")
    cli.add_argument("--link", type=Q, default=Q(0), help="epsilon in [-1/4,1/4]")
    cli.add_argument("--read", choices=("state", "export", "both"), default="both")
    args = cli.parse_args()
    if args.tau <= 0 or abs(args.link) > Q(1, 4):
        cli.error("use positive tau and |link| <= 1/4")
    print(f"N={args.blocks}, R=2, tau={args.tau}, eta={args.tau/(2*args.blocks)}, link={args.link}")
    print("B reuses each draw twice. L takes fresh large steps. F refreshes every microstep.")
    for read, rows in contrasts(args.blocks, args.tau, args.link):
        if args.read not in (read, "both"):
            continue
        print("\n" + ("Independent final read" if read == "export" else "Stored state, no final rounding"))
        print("contrast       X change       Y change          X - Y")
        for (a, b), row in rows.items():
            print(f"{a} - {b}   " + " ".join(f"{float(x):+14.9f}" for x in row))
        gap = rows["BF"][2]
        label = "overstates" if gap < 0 else "understates" if gap > 0 else "matches"
        print(f"At fixed eta, Y {label} the signed cost of reuse. Exact B-F gap = {gap}")
        if rows["BL"][2] * gap < 0:
            print("Using L as the baseline reverses the sign.")


if __name__ == "__main__":
    main()
