"""Recover exactly the historical columns used by src/analyze.py, in runs/ only."""
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

from common import data, read, write

ROOT = Path.cwd()
PY = sys.executable


def execute(folder, *cmd, **kwargs):
    subprocess.run(cmd, cwd=folder, check=True, **kwargs)


def compile_source(folder, task, name, output, *flags):
    source = ROOT / "history" / task / (name + ".cpp")
    execute(folder, "g++", "-std=c++17", "-O3", "-ffp-contract=off", *flags,
            source, "-o", output)


def airfoil(folder):
    source = ROOT / "history/airfoil"
    (folder / "sealed").mkdir()
    (folder / "data").mkdir()
    with zipfile.ZipFile("data/raw/airfoil.zip") as archive:
        archive.extract("airfoil_self_noise.dat", folder / "data")
    execute(folder, PY, source / "prepare.py")
    compile_source(folder, "airfoil", "flow", "sealed/flow.so", "-fPIC", "-shared")
    compile_source(folder, "airfoil", "scalar", "sealed/scalar")
    with (folder / "data/model.txt").open() as model, (folder / "sealed/scalar.txt").open("w") as out:
        execute(folder, "sealed/scalar", stdin=model, stdout=out)
    execute(folder, PY, source / "predict.py")
    rivals = [r for r in read(folder / "sealed/baselines.csv")
              if r["eval"] == "H" and int(r["R"]) in (64, 256, 512)]
    write(folder.parent / "rivals.csv", rivals)
    reference = read(ROOT / "history/airfoil/rivals.csv")
    diffs = []
    for a, b in zip(rivals, reference, strict=True):
        for k in b:
            if k in ("T", "R", "eval"):
                assert a[k] == b[k]
            else:
                diffs.append(abs(float(a[k])-float(b[k])))
    print("Airfoil rival forecasts, largest absolute discrepancy", max(diffs))
    assert max(diffs) <= 1e-12
    repeats = read(folder / "sealed/scrambles.csv")
    for row in read(folder / "sealed/predictions.csv"):
        if row["train"] != "H" or row["eval"] != "test" or int(row["R"]) not in (64, 256, 512):
            continue
        t, r = row["T"], row["R"]
        samples = [q for q in repeats if (q["train"], q["T"], q["R"]) == ("H", t, r)]
        assert [int(q["seed"]) for q in samples] == list(range(47001, 47017))
        deltas = np.array([float(q["delta"]) for q in samples])
        yield dict(T=t, R=r, training=deltas.mean(), heldout=row["delta"],
                   sensitivity=deltas.std(ddof=1)*3/4)


def yacht(folder):
    source = ROOT / "history/yacht"
    (folder / "pre").mkdir()
    os.environ["IN"] = str(ROOT / "data/raw")
    execute(folder, PY, source / "data.py")
    compile_source(folder, "yacht", "fourier", "pre/fourier.so", "-fPIC", "-shared")
    for script in ("exo", "response", "verify_pre"):
        execute(folder, PY, source / (script + ".py"))
    points = read(folder / "pre/points.csv")
    assert len(points) == 6
    # Selected comparators and deterministic allowances from the historical scorer.
    for target in ("Gamma", "DX", "DY"):
        for model in (("E",) if target == "DY" else ("P", "S", "S0", "E")):
            if target == "Gamma":
                col, bound = (None, 0.) if model == "E" else ("Gamma" + model, 2e-6)
            elif target == "DX":
                col, bound = "X" + model, (1e-5 if model == "E" else 12e-6)
            else:
                col, bound = "Y", 1e-5
            for row in points:
                yield dict(T=row["T"], R=row["R"], target=target, model=model,
                           prediction=row[col] if col else 0., numerical=bound)


def main():
    for task, generate in (("airfoil", airfoil), ("yacht", yacht)):
        data(task)  # check the two public archives before handing them to historical code
        out = ROOT / "runs/history"
        out.mkdir(exist_ok=True, parents=True)
        work = Path(tempfile.mkdtemp(prefix=task + "-", dir=out))
        name = task + "_forecasts.csv"
        write(out / name, generate(work))
        rows = read(out / name)
        errors = []
        for a, b in zip(rows, read(ROOT / "inputs" / name), strict=True):
            assert a.keys() == b.keys()
            for key in a:
                if key in ("T", "R", "model", "target", "numerical"):
                    assert a[key] == b[key], (key, a, b)
                else:
                    errors.append(abs(float(a[key]) - float(b[key])))
        print(task, len(rows), "rows, largest absolute discrepancy", max(errors), flush=True)
        np.testing.assert_allclose(errors, 0, atol=1e-12, rtol=0)


if __name__ == "__main__":
    main()
