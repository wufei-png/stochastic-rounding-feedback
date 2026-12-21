"""Post hoc budget for extra loss, separate from the prespecified tolerance on Gamma."""
import argparse
import csv
import math
from pathlib import Path

from scipy.stats import t

ROOT = Path(__file__).resolve().parents[1]


def rows(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def interval(row, family):
    mean = float(row["value"])
    n = int(row["n"])
    half = t.isf(0.025 / family, n - 1) * float(row["sd_before_transform"]) / math.sqrt(n)
    return mean, mean - half, mean + half


def data(replay=False):
    folders = ("runs/validation/tables", "runs/validation2/tables") if replay else (
        "validation/results", "validation/v2/results")
    cases = {}
    for version, folder in enumerate(folders, 1):
        for row in rows(ROOT / folder / "outcomes.csv"):
            if row["task"] in ("wide", "middle", "narrow", "fork"):
                continue
            case = cases.setdefault((version, int(row["id"])), {})
            case[row["target"]] = row
        for row in rows(ROOT / folder / "score.csv"):
            if row["group"] == "data" and row["target"] == "rms" and row["model"] == "y":
                cases[version, int(row["id"])]["pred"] = float(row["pred"])
    assert len(cases) == 45
    for case in cases.values():
        dx, dy = (float(case[k]["value"]) for k in ("dx", "dy"))
        assert math.isclose(dx - dy, float(case["rawGamma"]["value"]), abs_tol=1e-13)
    return cases


def decision(low, high, limit):
    return "allow" if high <= limit else "reject" if low > limit else "unresolved"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--round", type=int, choices=[1, 2], default=1)
    cli.add_argument("--id", type=int, default=32, help="cell in the selected round")
    cli.add_argument("--budget", type=float, default=.001, help="maximum extra loss allowed")
    cli.add_argument("--replay", action="store_true", help="read regenerated tables under runs/")
    args = cli.parse_args()
    cases = data(args.replay)
    if (args.round, args.id) not in cases or not math.isfinite(args.budget):
        cli.error("use a finite budget and a regression id (16..33 in round 1 or 0..26 in round 2)")
    case = cases[args.round, args.id]
    row = case["rms"]
    observed = float(row["value"])
    pred = case["pred"]
    eta = float(row["h"]) / int(row["R"])
    print(f"Round {args.round}, id {args.id}, {row['task']}, g={row['g']}, N={row['N']}, R={row['R']}, eta={eta:g}")
    print(f"Large-step RMS, discrete Y {pred:.6f}, measured {observed:.6f}, error {pred/observed-1:+.4%}")
    print(f"Post hoc budget {args.budget:g} for extra loss at fixed eta. Simultaneous 95% over 90 means.")
    for name in ("dy", "dx"):
        value, lo, hi = interval(case[name], 2 * len(cases))
        print(f"Delta_{name[-1].upper()} {value:.6f} [{lo:.6f}, {hi:.6f}]  {decision(lo, hi, args.budget)}")
    print("Raw difference %.6f. Control-adjusted Gamma %.6f." %
          (float(case["rawGamma"]["value"]), float(case["Gamma"]["value"])))
    print("The original three-way decision uses Gamma, a different quantity.")


if __name__ == "__main__":
    main()
