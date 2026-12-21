"""Run the three frozen plotters in a clean staging area, then compare every plot."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true", help="draw from regenerated aggregates")
    replay = parser.parse_args().replay
    os.chdir(ROOT)
    Path("runs").mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="plots-", dir=ROOT / "runs"))
    os.environ.update(OPENBLAS_NUM_THREADS="1", PYTHONPATH=str(ROOT / "src"),
                      MPLCONFIGDIR=str(ROOT / ".local/mpl"))
    layout = {
        "results": "formal/tables",
        "frozen": "formal/forecast",
        "finite/results": "finite/tables",
        "finite/frozen": "finite/forecast",
        "finite/exploratory": "finite-extra",
        "validation/v2/results": "validation2/tables",
    }
    for path, generated in layout.items():
        src = ROOT / "runs" / generated if replay else ROOT / path
        (work / path).mkdir(parents=True)
        for p in src.iterdir():
            if p.suffix in (".csv", ".json"):
                shutil.copyfile(p, work / path / p.name)
    for script, *args in (("src/plot.py", "results", "figures"),
                          ("finite/extra/plot.py", "finite/figures"), ("validation/figure.py",)):
        subprocess.run([sys.executable, ROOT / script, *args], cwd=work, check=True)
    pairs = {p: work / p for folder in ("figures", "finite/figures") for p in Path(folder).glob("*.png")}
    assert len(pairs) == 8
    pairs[Path("paper/v7/manuscript/figures/validation.pdf")] = work / "runs/validation2/figure.pdf"
    for reference, result in pairs.items():
        if result.read_bytes() != reference.read_bytes():
            raise SystemExit(f"Inspect renderer or input mismatch between {result} and {reference}")
    print(f"Eight PNGs and research Figure 1 match byte-for-byte in {work.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
