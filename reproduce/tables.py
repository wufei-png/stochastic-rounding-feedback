"""Reconstruct research Tables 1–4 and selected quantitative claims.

The four numbered tables use exact arithmetic or inputs and outcomes only.
Additional historical checks also read the earlier signed scores.
Use --replay for independently regenerated forecasts and outcomes.
"""
import argparse
from collections import Counter
import csv
from fractions import Fraction
import json
import math
from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples"))
from four_steps import contrasts

SECTIONS = ROOT / "paper/v7/manuscript/sections"


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def table(label, expected):
    # Check row identity and order as well as the printed numeric fields.
    text = (SECTIONS / ("model.tex" if label == "exact" else "validation.tex")).read_text()
    body = text.split(r"\label{tab:" + label + "}")[1].split(r"\midrule", 1)[1].split(r"\bottomrule")[0]
    lines = [x for x in body.splitlines() if "&" in x]
    for line, (name, fields) in zip(lines, expected, strict=True):
        source = [x.strip().replace("$", "").replace(r"\,", "")
                  for x in line.strip().removesuffix("\\\\").split("&")]
        if label == "data":
            # The last column describes preprocessing in words.
            assert len(source) == 4 and source[-1]
            source.pop()
        assert [name, *fields] == source, (label, name, fields, source)
        print(f"{name:<28}", *fields)


def exact():
    print("Table 1    N, Delta_X, Delta_Y, Gamma, same-interval gap")
    rows = []
    for n in (1, 2):
        modes = dict(contrasts(n))
        export = modes["export"]
        x, y, gamma = export["BF"]
        same = export["BL"][2]
        if n == 2:
            assert gamma == Fraction(-296192754240685811, 295147905179352825856)
            dx, dy, stored = modes["state"]["BF"]
            assert same > 0 and x > 0 and y > 0 and dx > dy > 0
            assert f"{float(stored):+.6f}" == "+0.000028"
            assert f"{float(gamma - stored):+.6f}" == "-0.001032"
        rows.append((str(n), [f"{float(x):.7f}", f"{float(y):.7f}",
                              f"{float(gamma):+.7f}", f"{float(same):+.7f}"]))
    table("exact", rows)


def abstract_example(rows):
    # Figure 2(a) uses fresh large steps. Figure 2(b) has a different target.
    selected = [r for r in rows if int(r["N"]) == 65536 and float(r["c"]) in (0, 1)]
    selected.sort(key=lambda r: float(r["c"]))
    assert [float(r["c"]) for r in selected] == [0, 1]
    assert all(int(r["n"]) == 16384 for r in selected)
    gaps = [float(r["adj_large"]) for r in selected]
    ratios = [gap / float(r["xi_target"]) for gap, r in zip(gaps, selected, strict=True)]
    assert 0 < gaps[1] < gaps[0] / 2
    tex = (SECTIONS.parent / "main.tex").read_text()
    abstract = tex.split(r"\begin{abstract}")[1].split(r"\end{abstract}")[0]
    line = " ".join(abstract.replace(r"\,", ",").split())
    assert "fresh thresholds at each of 65,536 steps" in line
    assert line.endswith(f"prediction from {ratios[0]:.3g} to {ratios[1]:.3g}.")
    print("Figure 2(a), N=65536, c=0 to 1. Gap decrease and ratios",
          f"{1 - gaps[1] / gaps[0]:.2%}", *(f"{x:.5f}" for x in ratios))


def earlier(replay):
    base = ROOT / ("runs/formal/tables" if replay else "results")
    finite = ROOT / ("runs/finite/tables" if replay else "finite/results")
    old = ROOT / ("runs/finite-dev" if replay else "finite/frozen")
    print("\nDevelopment and duration checks")
    air = read(base / "airfoil.csv")
    fixed = [x for x in air if x["R"] == "10000"]
    assert len(fixed) == 4 and all(float(r["native"]) + float(r["radN"]) < 0 <
                                    float(r["export"]) - float(r["radE"]) for r in fixed)
    print("Airfoil fixed vs refreshed, native/export sign reversals", len(fixed))
    yacht = [r for r in read(base / "yacht_scores.csv") if r["target"] == "Gamma" and r["model"] == "P"]
    assert len(yacht) == 6
    print("Yacht P errors above .001 even at lower limit", sum(float(r["AE_low"]) > .001 for r in yacht))
    fine = [r for r in read(base / "mesh.csv") if r["task"] == "diabetes" and int(r["N"]) >= 2048]
    assert len(fine) == 2 and all(-.05 < float(r["bias_lo"]) < float(r["bias_hi"]) < .05 for r in fine)
    print("Diabetes finest RMS biases", *(format(float(r["bias"]), ".3%") for r in fine))
    fam = read(base / "family.csv")
    assert len(fam) == 24
    abstract_example(fam)
    for arm in ("large", "block", "gamma"):
        target = "gamma_target" if arm == "gamma" else "xi_target"
        failures = sum(float(r[f"adj_{arm}_lo"]) > 1.2 * float(r[target]) for r in fam)
        assert failures == 24
        print(arm, "lower endpoint above 120% of prediction", failures)
    history = {r["arm"]: r for r in read(old / "history.csv") if r["m"] == "65536" and r["c"] == "0"}
    large = history["large"]
    share = float(large["D23"]) / (float(large["Xi"]) - float(large["lead"]))
    print("Cancellation at N=65536, per h. Leading, measured, D23, share of gap",
          *(f"{float(large[k]):.6f}" for k in ("lead", "Xi", "D23")), f"{share:.2%}")
    xi = {a: float(v["Xi"]) for a, v in history.items()}
    assert math.isclose(xi["block"] - xi["large"], xi["reuse"], abs_tol=1e-12)
    assert math.isclose(xi["block"] - xi["fine"], xi["gamma"], abs_tol=1e-12)
    print("Same interval, change, Gamma", *(f"{z:.6f}" for z in
          (xi["reuse"], xi["large"] - xi["fine"], xi["gamma"])))
    duration = [r for r in read(finite / "score.csv") if r["target"] == "D23" and
                float(r["eps"]) == 0 and r["model"] == "B" and r["control"] == "cal_U" and r["m"] == "65536"]
    assert len(duration) == 2
    for r in duration:
        b, rival, obs, lo, hi = (float(r[k]) for k in ("forecast", "baseline", "value", "lo", "hi"))
        assert .95*b <= lo <= hi <= 1.05*b and (hi-lo)/2 <= .0012 and hi-lo < abs(b-rival)
        lower = min(abs(z-rival) - abs(z-b) for z in (lo, hi))
        assert lower > 0 and math.isclose(lower, float(r["gain_lo"]), abs_tol=1e-13)
        print("tau", r["tau"], "B, calibrated U, measured [interval]",
              f"{b:.6f} {rival:.6f} {obs:.6f} [{lo:.6f}, {hi:.6f}]")
    gain = mean(float(r["gain_lo"]) for r in duration)
    assert gain > .0015
    print(f"Lower bound on improvement {gain:.6f}")


def load(version, replay):
    v = "validation" if version == 1 else "validation/v2"
    out = ROOT / ("runs/validation" if version == 1 else "runs/validation2")
    inputs = out / "precalc" if replay else ROOT / v / "frozen"
    results = out / "tables" if replay else ROOT / v / "results"
    pred = read(inputs / "predictions.csv")
    records = read(results / "outcomes.csv")
    obs = {(r["id"], r["target"]): r for r in records}
    assert len(obs) == len(records) == 17 * len(pred)
    for p in pred:
        for k in ("L", "P", "F", "same", "change", "Gamma", "rms"):
            a = obs[p["id"], k]
            assert all(p[key] == a[key] for key in ("id", "task", "N", "R", "g", "n", "h", "key"))
            p[k] = tuple(float(a[v]) for v in ("value", "lo", "hi"))
        assert abs(p["same"][0] + p["change"][0] - p["Gamma"][0]) < 1e-13
    return pred, json.loads((inputs / "problems.json").read_text())


def forecast(p, target, model):
    return 0. if model == "zero" else float(p[target + "_" + model])


def mae(cells, target, model, controlled=False):
    return mean(abs(forecast(p, target, model) - p[target][0]) /
                (float(p["h"]) if controlled else 1.) for p in cells)


def classification(p, model, t):
    def zone(x):
        return (x > t) - (x < -t)
    _, lo, hi = p["Gamma"]
    if zone(lo) != zone(hi):
        return "?"
    return "hit" if zone(lo) == zone(forecast(p, "Gamma", model)) else "miss"


def band(p, target, model):
    _, lo, hi = p[target]
    f = forecast(p, target, model)
    left, right = (f / 1.05, f / .95) if target == "rms" else (f - .2*abs(f), f + .2*abs(f))
    if left <= lo and hi <= right:
        return "in"
    return "out" if hi < left or lo > right else "?"


def validation(replay):
    first, obj = load(1, replay)
    second, other = load(2, replay)
    ctrl, regress = first[:16], first[16:]
    assert (len(ctrl), len(regress), len(second)) == (16, 18, 27)
    print("\nTable 2    Equal-cell MAE per h for L, B-L, Gamma")
    models = [("Zero", "zero"), ("Unconditioned", "free"), ("Calibrated", "cal"),
              (r"Theorem~\ref{thm:regular}", "limit"), ("Independent background", "ind"),
              ("Local replacement", "local")]
    table("controlled", [(name, [f"{mae(ctrl, k, m, True):.5f}"
                                 for k in ("L", "same", "Gamma")]) for name, m in models])
    warnings = Counter((float(p["chi"]) > .5, band(p, "L", "limit")) for p in ctrl)
    print("Jump alerts, true/false/missed", warnings[True, "out"], warnings[True, "in"], warnings[False, "out"])
    print("\nTable 3    Selected rows and predictor counts")
    obj.update(other)
    tasks = ["power", "estate", "red", "abalone", "auto", "energy"]
    labels = ["Power Plant", "Real Estate", "Wine Quality", "Abalone", "Auto MPG", "Energy Efficiency"]
    table("data", [(name + r"~\cite{" + key + "}", [str(obj[key][k]) for k in ("rows", "d")])
                   for name, key in zip(labels, tasks)])
    print("\nRound 1 regression Gamma MAE in millionths")
    for method in ("zero", "limit", "ind", "local"):
        print(method, f"{mae(regress, 'Gamma', method)*1e6:.1f}")
    print("\nTable 4    Gamma MAE in millionths by objective and overall, hits at 100 and 1000")
    rows = []
    for label, method in [("Zero", "zero"), ("Drift", "limit"), ("Independent", "ind"),
                          ("Local", "local"), ("Moment", "moment"), ("Hybrid", "hybrid")]:
        per_task = [mae([p for p in second if p["task"] == task], "Gamma", method) for task in tasks[3:]]
        fields = [f"{e*1e6:.0f}" for e in per_task] + [f"{mae(second, 'Gamma', method)*1e6:.1f}"]
        for t, n in ((.0001, 23), (.001, 27)):
            counts = Counter(classification(p, method, t) for p in second)
            assert counts["?"] == len(second) - n
            fields.append(f"{counts['hit']}/{n}")
        rows.append((label, fields))
    table("second", rows)
    print("Local 20% band", dict(Counter(band(p, "Gamma", "local") for p in second)))
    for other in ("local", "ind"):
        def improvement(p, actual):
            return abs(forecast(p, "Gamma", other)-actual) - abs(forecast(p, "Gamma", "hybrid")-actual)
        # Piecewise linear, monotone between the two forecasts and constant elsewhere.
        bounds = [sorted(improvement(p, z) for z in p["Gamma"][1:]) for p in second]
        saving = mean(improvement(p, p["Gamma"][0]) for p in second)
        print(f"Hybrid saving vs {other} {1e6*saving:.1f}",
              *(f"{1e6*mean(v):.1f}" for v in zip(*bounds)))
    naturals = regress + second
    settings = {(p["task"], p["N"], p["g"]) for p in naturals}
    assert len(settings) == 33
    print("Large-step RMS settings", len(settings))
    for model in ("lead", "y", "closed"):
        err = max(abs(forecast(p, "rms", model)/p["rms"][0] - 1) for p in naturals)
        print(model, dict(Counter(band(p, "rms", model) for p in naturals)), f"max {err:.3%}")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled.")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--replay", action="store_true")
    args = cli.parse_args()
    exact()
    earlier(args.replay)
    validation(args.replay)
