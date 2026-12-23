"""Compare the original research plots and the three figures in the author manuscript."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from record import experiment_tag

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--replay", action="store_true", help="original plots from regenerated aggregates")
    modes.add_argument("--paper-only", action="store_true", help="paper PDFs from the signed v1.0.0 tables")
    args = parser.parse_args()
    os.chdir(ROOT)
    Path("runs").mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="plots-", dir=ROOT / "runs"))
    os.environ.update(OPENBLAS_NUM_THREADS="1", PYTHONPATH=str(ROOT / "src"),
                      MPLCONFIGDIR=str(ROOT / ".local/mpl"))
    if not args.replay:
        experiment_tag()
        source = ROOT / "paper/v7/manuscript/figures"
        output = work / "paper"
        subprocess.run([sys.executable, source / "make_figures.py", "--repo", ROOT,
                        "--output-dir", output], check=True)
        for name in ("geometry.pdf", "weak-link.pdf", "validation.pdf"):
            if (output / name).read_bytes() != (source / name).read_bytes():
                raise SystemExit(f"Paper figure mismatch in {output / name}")
        print(f"Paper Figures 1–3 match byte-for-byte in {output.relative_to(ROOT)}")
    if args.paper_only:
        return
    research_plots(work, args.replay)


def research_plots(work, replay):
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
    pairs[Path("evidence/validation-v1.0.0.pdf")] = work / "runs/validation2/figure.pdf"
    for reference, result in pairs.items():
        if result.read_bytes() != reference.read_bytes():
            raise SystemExit(f"Inspect renderer or input mismatch between {result} and {reference}")
    print(f"Eight research PNGs and v1.0.0 Figure 1 match byte-for-byte in {work.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
