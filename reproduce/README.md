# CPU reproduction

[What the comparisons mean](../RESEARCH.md) · [Evidence by claim](../evidence/index.md) · [Checks and resource estimate](../evidence/acceptance.md) · [Archive checksums and rights](../evidence/data.md)

## Start in an empty directory

Use a complete clone at the release tag. A source ZIP lacks the Git objects required by the signed checks. The release Git bundle also works offline. Keep the original line endings on Linux. Neither a second project nor a policy checkpoint is needed.

~~~bash
git clone --branch v1.0.0 https://github.com/wufei-png/stochastic-rounding-feedback.git
cd stochastic-rounding-feedback
git -c gpg.ssh.allowedSignersFile="$PWD/reproduce/allowed_signers" verify-tag v1.0.0
git status --short
git rev-parse HEAD
git rev-parse --is-shallow-repository
python3 examples/four_steps.py
bash reproduce/run tables | cmp - evidence/numbers.txt
~~~

Expect a clean status and `false` for the shallow check. The last two commands use only Python 3.10+ and standard utilities. They enumerate the exact short paths and check the four numerical tables in the seventh manuscript from versioned inputs. See [the options and expected signs](../examples/README.md).

For the complete calculation use the following environment.

* Linux x86-64-v3, Bash, GNU coreutils, GNU Make, GNU time at `/usr/bin/time`, GCC with C++17 and OpenMP, Git with SSH signature verification and `ssh-keygen`. Allow about 4 GiB free for the checkout, packages and one complete replay, in addition to system tools and TeX. No GPU required.
* Install uv and use CPython 3.11.14 for the closest match. [Project constraints](../pyproject.toml) and [uv.lock](../uv.lock) pin the numerical environment. The interpreter minor version is fixed. For the first setup, uv needs access to its package sources or a populated local cache.
* For the research manuscript install TeX Live with pdfLaTeX, BibTeX, latexmk, standard fonts and LaTeX packages, and Poppler tools `pdfinfo`, `pdftotext` and `pdftoppm`. The [independent build directions](../paper/README.md) use system Python and the [official APT styles](../paper/README.md), fetched automatically or supplied via APT_ZIP.

~~~bash
uv sync --frozen --python 3.11.14
bash reproduce/run check
bash reproduce/run airfoil
.venv/bin/python examples/mesh.py
.venv/bin/python examples/budget.py
~~~

The two checks that are most informative together are the red wine budget and the fresh RMS forecast in the same printed row. The case was chosen after the outcomes were known.

## Complete replay

From the clone root after synchronization, run

~~~bash
set -euo pipefail
mkdir -p .local
/usr/bin/time -v bash reproduce/run full 2>&1 | tee .local/full.log
git status --short
~~~

Look for `Full reproduction passed`, exit zero and a clean status. A first run fetches the public files and generates the streams. Plan on about half an hour on the [tested CPU](../evidence/acceptance.md). The default thread counts are four in the initial batch and six in the duration and validation batches, with single-threaded BLAS. The C++ builds disable floating-point contraction. Keep Python assertions enabled. To measure a cold run, use a new clone without `.venv/`, `runs/`, `build/`, `.local/` or `data/raw/`.

## Stages and independent routes

Use `bash reproduce/run MODE` for one row of this table. The [front end](run) and [experiment driver](experiments) call the versioned programs in their original locations. Every mode uses the root as its working directory. The full path is `demo → check → inputs → legacy → initial → finite → validation → compare → papers`. The single-task routes `airfoil`, `forecast`, `figures` and `tables` expose parts of that work separately.

| Mode | Read or compute | Result |
|---|---|---|
| `demo` | No installation or data, rational probabilities | B−L, L−F and B−F for both reads |
| `tables` | Exact example plus saved objectives, predictions and outcomes | [Numerical rows of Tables 1–4 and additional claims](../evidence/numbers.txt) checked against TeX by [tables.py](tables.py) |
| `check` | Full history and installed dependencies, no input downloads | Verify signatures, receipts, locks, paper and predictor sources. Run kernel tests and exact checks. Recalculate the policy arithmetic and historical scores, research table rows, enclosure, examples and figures. No new full endpoint batch. |
| `figures` | Saved tables only | Redraw three root and five finite PNGs plus research Figure 1 with the original plotters. Compare bytes in a new `runs/plots-*/`. |
| `airfoil` | One public archive and the initial kernel | Run the original 65,536 streams and check all 16 rows. Temporary arrays are discarded. |
| `inputs` | Eight UCI archives plus two installed diabetes files | Check raw data, generate and compare both external schedules and problem matrices. |
| `legacy` | Airfoil and Yacht archives | Build both historical predictors under `runs/history/`. Compare their selected output and the Airfoil rivals. See [scope](../history/README.md). |
| `forecast` | First-batch data, published calibration and frozen validation objectives | Recompute numerical predictions for all four batches without new simulation endpoints. The first two write `runs/prediction-only/` and `runs/finite-prediction/`. The others write `precalc/`. |
| `initial` | First-batch data and summaries | Forecast, simulate 46 jobs, score, audit and run 11 exploratory interventions. Write `runs/formal/` and `runs/channel/`. |
| `finite` | Run `initial` first for old endpoints | Forecast, simulate and score ten jobs. Rebuild calibration, mechanism checks, follow-ups and 24 + 10 reconstructions. Write `runs/finite/`, `runs/finite-dev/` and `runs/finite-extra/`. |
| `validation` | Two sets of frozen objectives | Forecast both rounds, run 34 + 27 jobs, score, check end states and reconstruct 1,037 mean and interval triples. Rebuild diagnostics and the moment pilot under `runs/validation/` and `runs/validation2/`. |
| `compare` | After `inputs`, `legacy`, `initial`, `finite` and `validation` | Inspect receipts and SHA-256 digests, compare regenerated files byte for byte, then repeat table, historical score, budget and figure checks with regenerated values. |
| `papers` | Python 3, TeX, Poppler and the APT ZIP | Check all 23 source files in a fresh directory, build and compare 42 rendered pages and extracted text with the frozen PDF. |

The complete run checks all three layers of the historical comparison. The old predictor code computes values, the numerical simulator recreates the selected legacy endpoints, and [the separate scorer](../history/score.py) compares the two. Use `.venv/bin/python history/score.py` to inspect the scores before simulation and add `--replay` after `legacy` and `initial`. The signed Airfoil and Yacht point tables are also the comparators used by the original analysis. The scheduled prediction methods are defined by their own locks. The later validation kernels intentionally start from the frozen objectives. `inputs` independently regenerates those exact bytes first.

### Partial runs without raw archives

With an installed environment, `check` uses only the checkout. For a full offline replay cache the original zips under the [eight names](../evidence/data.md) in `data/raw/`. If a publisher archive cannot be obtained, the two validation rounds can still be replayed from the supplied matrices. This skips verification of the raw data to matrix step. From the root run

~~~bash
bash validation/replay.sh verify
bash validation/replay.sh forecasts
bash validation/replay.sh endpoints
bash validation/replay.sh compare
~~~

For the ten confirmation cells alone, use `make -f finite/Makefile confirm` and `make -f finite/extra.mk compare-finite`. This uses the published calibration. The additional history and follow-up stages of `finite` need the earlier outputs.

## Replaying offline

After downloading and verifying the [release assets](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.0.0), clone the bundle instead of the URL. Keep the Git bundle intact. The large arrays are regenerated locally.

~~~bash
sha256sum -c SHA256SUMS
git clone --branch v1.0.0 stochastic-rounding-feedback-v1.0.0.bundle replay
cd replay
git -c gpg.ssh.allowedSignersFile="$PWD/reproduce/allowed_signers" verify-tag v1.0.0
~~~

For a fully offline run also prepare the pinned interpreter, package cache, build tools, [eight public ZIP files](../evidence/data.md) in `data/raw/` and the [APT ZIP](../paper/README.md) via `APT_ZIP`. Use `uv sync --offline --frozen --python 3.11.14` and run the same stages.

## Trust, failures and reruns

[record.py](record.py) uses the included [public key](allowed_signers) for this invocation only. It requires the complete signed chain, the original 23 commits through `a51ee47` and the unchanged original research files other than the entry README. A shallow clone needs `git fetch --unshallow`. The verifier targets an unmodified release. Local commits with a different key fail that test. To inspect the provenance directly, use

~~~bash
git -c gpg.ssh.allowedSignersFile="$PWD/reproduce/allowed_signers" log --reverse --format='%H %G? %GF %s'
git show --stat ce9bf77
git show c9f16dd:finite/results/receipt.json
~~~

Match the ED25519 fingerprint `SHA256:HwYAdDENGV99kxXntC7NXzysw+alqqjNCSUrQOK/5JA` against an independently trusted copy if identity matters. A public key included in the clone supports consistency checks. The local Git order and receipts do not independently establish when the work happened.

Use one writer per checkout. The drivers write 20-second heartbeats to `runs/{formal,finite,validation,validation2}/latest.json`. Inspect the individual `attempt-*/` logs, failed stage and exit code. On interruption rerun the same mode. A completed job can be reused after its specification, binary and file hashes all match. Other jobs restart at their first stream. Do not pool partial runs, alter the locks or regenerate the seals. The original reduction step in `make all-results` writes its receipt under `runs/formal/`.

Check errors at the earliest differing stage. The root numerical comparators allow small floating-point tolerances. The final replay check goes further and requires exact bytes for the research CSV and JSON pairs, endpoint digests and plots. Different compilers, architecture flags, libraries, fonts or renderers can affect that test. On an older x86-64 host, `ARCH=-march=x86-64 bash reproduce/run initial` allows a diagnostic build. Changing the instruction set can change a rounding decision. Preserve the mismatching files and compare distributions or entries before interpreting a difference.

For the binary layout and original stage-specific rules see [initial](../docs/RUN.md), [finite steps](../finite/RUN.md) and [validation](../validation/README.md). The validation raw files have `n` rows and `6d+3` little-endian binary64 entries per row in C order. They contain X and Y for L, B and F in that order, the two controls for L and F, and the predicted variance sum for the L discrepancy.
