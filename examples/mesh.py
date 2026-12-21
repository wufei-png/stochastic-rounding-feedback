"""Predict fresh large-step synchronous RMS from the objective alone, without endpoints."""
import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / sub) for sub in ("src", "finite/extra", "validation")]

import numpy as np
from enclosure import matrix
from theory import covariance


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    models = {}
    for sub in ("validation", "validation/v2"):
        models.update(json.loads((ROOT / sub / "frozen/problems.json").read_text()))
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--task", choices=sorted(models), default="abalone")
    group.add_argument("--json", type=Path, help='object with numeric arrays "M", "a", "x" (initial state)')
    cli.add_argument("--grid", type=float, default=.25)
    cli.add_argument("--blocks", type=int, default=32)
    cli.add_argument("--tau", type=float, default=2.)
    cli.add_argument("--tolerance", type=float, default=.05)
    args = cli.parse_args()
    spec = json.loads(args.json.read_text()) if args.json else models[args.task]
    n, tau, g, tol = args.blocks, args.tau, args.grid, args.tolerance
    if n < 1 or not 0 < tol < 1 or not all(math.isfinite(z) and z > 0 for z in (tau, g)):
        cli.error("use positive blocks, duration and grid, and a tolerance between 0 and 1")
    M, a, x = (np.asarray(spec[k], dtype=float) for k in ("M", "a", "x"))
    if (a.ndim != 1 or not a.size or x.shape != a.shape or M.shape != (a.size, a.size)
            or not all(np.isfinite(z).all() for z in (M, a, x))
            or not np.allclose(M, M.T, rtol=0, atol=1e-14) or np.linalg.eigvalsh(M).min() <= 0):
        cli.error("M must be symmetric positive definite with compatible vectors a and x")
    h = tau / n
    _, B = covariance(M, a, x, g, tau)
    lead = h**.75 * math.sqrt(np.trace(B))
    lo, forecast, hi = matrix(dict(N=n, h=h, g=g), dict(M=M, a=a, x=x))
    print(f"{args.json or args.task}, g={g:g}, N={n}, tau={tau:g}, h={h:g}. Per-step refresh only.")
    print(f"Leading RMS {lead:.8f}. Discrete Y {forecast:.8f}. Enclosure [{lo:.8f}, {hi:.8f}].")
    if forecast > 0:
        diff = lead/forecast - 1
        print(f"Leading / discrete Y minus one = {diff:+.3%}. Alert at {tol:g} = {abs(diff) > tol}.")
        sufficient = forecast >= (1 - tol)*hi and forecast <= (1 + tol)*lo
        print(f"Enclosure narrow enough for this tolerance on discrete Y = {sufficient}.")
    else:
        print("Zero prediction. Relative error is undefined.")
    print("Floating-point bounds without outward rounding. This check cannot price reuse.")


if __name__ == "__main__":
    main()
