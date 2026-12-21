"""Run just the historical Airfoil schedule, then change the terminal read."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.update(OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", OMP_NUM_THREADS="4")

from analyze import legacy_air
from common import read
from design import schedule, spec
from run import check_tables


def main():
    os.chdir(ROOT)
    subprocess.run(["make", "build/sim"], check=True)
    job, = (j for j in schedule() if j["task"] == "airfoil")
    Path("runs").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="airfoil-", dir="runs") as tmp:
        work = Path(tmp)
        (work / "raw").mkdir()
        dest = work / "raw" / ("%02d.f64" % job["id"])
        subprocess.run(["build/sim", dest], input=spec(job).encode(), check=True)
        legacy_air(work, job)
        check_tables(work / "tables", Path("results"))
        rows = read(work / "tables/airfoil.csv")
    print("65,536 paired streams. Loss with fixed threshold minus loss with per-step refresh.")
    print("Native uses the next scheduled draw. Export integrates a new draw.")
    print("steps    objective    native [simultaneous interval]     export [simultaneous interval]")
    fixed = [r for r in rows if r["R"] == "10000"]
    assert len(fixed) == 4
    for row in fixed:
        n, dn, e, de = (float(row[k]) for k in ("native", "radN", "export", "radE"))
        assert n + dn < 0 < e - de
        print(f"{row['T']:>5}    {row['eval']:<9}    {n:+.6f} [{n-dn:+.6f}, {n+dn:+.6f}]"
              f"    {e:+.6f} [{e-de:+.6f}, {e+de:+.6f}]")
    print("All 16 rows agree with results/airfoil.csv. Reuse wins on native loss and loses on export here.")


if __name__ == "__main__":
    main()
