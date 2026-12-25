"""Check local signed ancestry, the four forecast locks and complete replay coverage."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = "a51ee47bc3df31e08857d58c22010829b45cd24a"
LAST_ORIGINAL = "be55d8bfe7905e030237aafea51472a62048b8d7"  # v1.1.1
RELEASE_KEY = "SHA256:IqR8h4JxNGVHkyhI9fXVt9QIFNC9RKZt1i5IpyaGvpU"
ORIGINAL_KEY = "SHA256:HwYAdDENGV99kxXntC7NXzysw+alqqjNCSUrQOK/5JA"
EXPERIMENT_TAG = "9c8d0ec5d4d094ab28ffb12a12947c78e64a57dd"
# Forecast, simulation code, sealed tables, location, run, number of jobs
BATCHES = [
    ("ddf2a03", "ddf2a03", "8b34c5f", ".", "formal", 46),
    ("ce9bf77", "ce9bf77", "c9f16dd", "finite", "finite", 10),
    ("2aa1950", "42d25c4", "c848e8b", "validation", "validation", 34),
    ("f7e3e36", "4951b63", "9e2dd28", "validation/v2", "validation2", 27),
]


def git(*args):
    return subprocess.check_output(["git", "-c", "gpg.ssh.allowedSignersFile=" +
                                    str(ROOT / "reproduce/allowed_signers"), *args], text=True).strip()


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def experiment_tag():
    if git("tag", "--list", "v1.0.0", "--format=%(objectname)") != EXPERIMENT_TAG:
        raise SystemExit("Expected the original signed v1.0.0 tag. See reproduce/README.md.")
    git("verify-tag", "v1.0.0")
    git("merge-base", "--is-ancestor", "v1.0.0", "HEAD")


def history():
    if git("rev-parse", "--is-shallow-repository") != "false":
        raise SystemExit("Full history needed. Use git fetch --unshallow and retry.")
    experiment_tag()
    original = git("rev-parse", "v1.0.0:paper/v7/manuscript/figures/validation.pdf")
    if git("hash-object", "evidence/validation-v1.0.0.pdf") != original:
        raise SystemExit("The original validation plot differs from v1.0.0.")
    git("merge-base", "--is-ancestor", BASE, "HEAD")
    originals = git("ls-tree", "-r", "--name-only", BASE).splitlines()
    originals.remove("README.md")
    git("diff", "--exit-code", "--quiet", BASE, "--", *originals)
    old = git("rev-list", "--count", BASE)
    assert old == "23"
    git("merge-base", "--is-ancestor", LAST_ORIGINAL, "HEAD")
    original_chain = set(git("rev-list", LAST_ORIGINAL).splitlines())
    commits = git("log", "--format=%H %G? %GF").splitlines()
    for row in commits:
        oid, *signature = row.split()
        expected = ORIGINAL_KEY if oid in original_chain else RELEASE_KEY
        if signature != ["G", expected]:
            raise SystemExit(f"Check signature on {oid}. Git with SSH support and ssh-keygen are required.")
    print(f"Checked {len(commits)} signatures including {old} through {BASE[:7]}.")
    print(f"All {len(originals)} pre-integration files other than README.md are unchanged.")
    previous = "aa089ae"
    for forecast, code, seal, folder, run, count in BATCHES:
        for commit in (forecast, code, seal):
            git("merge-base", "--is-ancestor", previous, commit)
            previous = commit
        src = Path(folder)
        receipt_path = src / "results/receipt.json"
        receipt = json.loads(receipt_path.read_text())
        assert receipt["status"] == "complete"
        assert git("rev-parse", code) == receipt.get("generator", receipt.get("run", receipt.get("commit")))
        assert git("rev-parse", forecast) == receipt.get("forecast", receipt.get("lock", receipt.get("generator")))
        git("diff", "--exit-code", "--quiet", forecast, "--", str(src / "frozen"))
        git("diff", "--exit-code", "--quiet", seal, "--", str(receipt_path))
        with (src / "frozen/jobs.csv").open() as f:
            assert len(list(csv.DictReader(f))) == count
        print(f"{run} {forecast} -> {code} -> {seal}, {count} jobs, "
              f"predictions SHA-256 {digest(src / 'frozen/predictions.csv')}")
    git("merge-base", "--is-ancestor", previous, BASE)


def replay():
    pairs = {}
    for _, _, _, folder, run, count in BATCHES:
        src, dest = Path(folder), Path("runs", run)
        state = json.loads((dest / "latest.json").read_text())
        assert state["status"] == state["stage"] == "complete" and state["exit"] == 0
        assert len(list((dest / "raw").glob("*.f64"))) == count
        for i in range(count):
            path = dest / "raw" / f"{i:02d}.f64"
            assert digest(path) == json.loads(path.with_suffix(".json").read_text())["sha"]
        for path in (src / "frozen").iterdir():
            if path.name == "manifest.json" and folder == "finite":
                continue  # this is the historical lock itself
            forecast = "precalc" if run.startswith("validation") else "forecast"
            out = dest / forecast
            if run == "finite" and path.stem in ("history", "history_check", "switch"):
                out = Path("runs/finite-dev")
            pairs[path] = out / path.name
        for path in (src / "results").glob("*.csv"):
            out = dest if run == "formal" and path.name == "audit.csv" else dest / "tables"
            pairs[path] = out / path.name
        print(f"{run} at {state['commit'][:12]}, {count} per-job byte digests match replay receipts")
    for task in ("airfoil", "yacht"):
        name = task + "_forecasts.csv"
        pairs[Path("inputs", name)] = Path("runs/history", name)
    for path in Path("finite/exploratory").glob("*.csv"):
        pairs[path] = Path("runs/finite-extra") / path.name
    for path in Path("results/exploratory").glob("*.csv"):
        out = "channel" if path.stem in ("channel", "check") else "formal/exploration"
        pairs[path] = Path("runs", out, path.name)
    for name in ("development", "diagnosis"):
        out = "validation" if name == "development" else "validation2"
        pairs[Path("validation/v2", name + ".csv")] = Path("runs", out, name + ".csv")
    pairs[Path("validation/enclosure.csv")] = Path("runs/validation/enclosure.csv")
    for src, dest in pairs.items():
        if src.read_bytes() != dest.read_bytes():
            raise SystemExit(f"Byte mismatch between {src} and {dest}")
    print(f"Strict replay matched {len(pairs)} CSV/JSON files byte-for-byte.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    os.chdir(ROOT)
    history()
    if parser.parse_args().replay:
        replay()
