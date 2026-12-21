"""Re-score the selected historical contrasts. All changes are reuse minus fresh."""
import argparse
import csv
from pathlib import Path
from statistics import mean


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def key(r):
    return r["T"], r["R"]


def airfoil(predictions, observations, rivals):
    pred = {key(r): r for r in rows(predictions / "airfoil_forecasts.csv")}
    base = {key(r): r for r in rows(rivals)}
    assert pred.keys() == base.keys() and len(pred) == 6
    primary = [r for r in rows(observations / "airfoil.csv")
               if r["eval"] == "training" and key(r) in pred]
    assert len(primary) == 6
    points = []
    for r in primary:
        p = pred[key(r)]
        obs, radius = float(r["export"]), float(r["radE"])
        f, se3 = float(p["training"]), float(p["sensitivity"])
        assert f >= .001 and obs - radius > .001 and se3 <= .001/3
        points.append((obs, radius, f, se3, base[key(r)]))
    worst = max(abs(f-y)+rad for y, rad, f, _, _ in points)
    assert worst <= .001
    print("Airfoil training, MAE and worst upper error",
          f"{mean(abs(f-y) for y, _, f, _, _ in points):.8f} {worst:.8f}")
    print("rival        MAE          lower gain after integration sensitivity")
    for rival in ("zero", "diagonal", "linear", "scalar_flow"):
        errors, bounds = [], []
        for y, radius, f, se3, b in points:
            x = float(b[rival])
            errors.append(abs(x-y))
            bounds.append(min(abs(x-z) - abs(f-z) for z in (y-radius, y+radius)) - se3)
        print(f"{rival:12} {mean(errors):.8f}   {mean(bounds):.8f}")
        assert mean(bounds) > .0005
    misses = [key(r) for r in rows(observations / "airfoil.csv") if r["eval"] == "heldout"
              and key(r) in pred and abs(float(pred[key(r)]["heldout"]) -
              float(r["export"])) - float(r["radE"]) > .001]
    print("Held-out confirmed misses", misses)


def yacht(predictions, observations):
    levels = {key(r): r for r in rows(observations / "yacht.csv")}
    pred = rows(predictions / "yacht_forecasts.csv")
    assert len(levels) == 8 and len(pred) == 54
    for target in ("Gamma", "DX", "DY"):
        models = ("P", "S", "S0", "E") if target != "DY" else ("E",)
        selected = {(key(r), r["model"]): r for r in pred if r["target"] == target}
        print(f"Yacht {target}, MAE, confirmed misses, gain over row model, lower gain")
        for model in models:
            errors, misses, gains, lower = [], [], [], []
            for k, r in levels.items():
                if k[1] == "1":
                    continue
                y, lo, hi = (float(r[target + suffix]) for suffix in ("", "_lo", "_hi"))
                main, other = (selected[k, m] for m in (models[0], model))
                f, b = float(main["prediction"]), float(other["prediction"])
                pad, extra = float(main["numerical"]), float(other["numerical"])
                errors.append(abs(b-y))
                misses.append(max(lo-b, b-hi) - extra > .001)
                gains.append(abs(b-y)-abs(f-y))
                lower.append(min(abs(b-z)-abs(f-z) for z in (lo, hi)) - pad - extra)
            assert len(errors) == 6
            bounds = "" if model == models[0] else f"    {mean(gains):.8f}    {mean(lower):.8f}"
            print(f"{model:4} {mean(errors):.8f}    {sum(misses)}{bounds}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--replay", action="store_true")
    replay = cli.parse_args().replay
    p = Path("runs/history" if replay else "inputs")
    out = Path("runs/formal/tables" if replay else "results")
    airfoil(p, out, Path("runs/history/rivals.csv" if replay else "history/airfoil/rivals.csv"))
    yacht(p, out)
