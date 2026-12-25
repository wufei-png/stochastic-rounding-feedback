# CPU reproduction

[What the comparisons mean](../RESEARCH.md) · [Evidence by claim](../evidence/index.md) · [Checks and resource estimate](../evidence/acceptance.md) · [Archive checksums and rights](../evidence/data.md)

## Start in an empty directory

The v1.1.2 package contains the 48-page manuscript with updated affiliation and acknowledgements. Previous signed releases retain their own PDFs and checksums.

Choose the shortest route that answers your question. Use a complete clone or the [release bundle](#replaying-offline) for the experiment history and figure redraw. Keep the original line endings on Linux.

| Goal | Command from the clone root | Requirements |
|---|---|---|
| Rebuild the 48-page [paper](../paper/README.md) | `bash reproduce/run papers` | Python 3, TeX Live, Poppler and the official APT ZIP. Also works in the GitHub source archive. |
| Check [Tables 1–4](../evidence/index.md#figures-and-tables) | `bash reproduce/run tables` | Python 3.10+ only. Also works in the GitHub source archive. |
| Redraw the three paper figures | `bash reproduce/run paper-figures` | Git clone with the signed v1.0.0 tag, SSH signature verification and the pinned Python environment below |
| Check the signed experiments and both sets of figures | `bash reproduce/run check` | Full history, pinned environment and C++ tools |
| Recompute all four batches and rebuild the paper | `bash reproduce/run full` | All of the above plus the public inputs |

~~~bash
git clone --branch v1.1.2 https://github.com/wufei-png/stochastic-rounding-feedback.git
cd stochastic-rounding-feedback
git -c gpg.ssh.allowedSignersFile="$PWD/reproduce/allowed_signers" verify-tag v1.1.2 v1.1.1 v1.1.0 v1.0.0
git -c gpg.ssh.allowedSignersFile="$PWD/reproduce/allowed_signers" verify-commit HEAD
git status --short
git rev-parse HEAD
git rev-parse 'v1.0.0^{commit}'
(cd paper/v7 && sha256sum -c SHA256SUMS)
git rev-parse --is-shallow-repository
python3 examples/four_steps.py
bash reproduce/run tables | cmp - evidence/numbers.txt
~~~

Verify that `git rev-parse HEAD` matches `git rev-parse v1.1.2^{commit}`. Expect a clean status, v1.0.0 at `8ba615219d46842abb7672ee1b0ace22985fcb04` and `false` for the shallow check. The last two commands use only Python 3.10+ and standard utilities. They enumerate the exact short paths and check the four numerical tables and the abstract’s Figure 2(a) ratios from versioned inputs. See [the options and expected signs](../examples/README.md).

The [v1.1.2 receipt](https://github.com/wufei-png/stochastic-rounding-feedback/releases/download/v1.1.2/reproduction.json) covers the 48-page manuscript, the retained evidence and the figure redraw. The [v1.1.0 receipt](https://github.com/wufei-png/stochastic-rounding-feedback/releases/download/v1.1.0/reproduction.json) records the earlier 117-job replay. The signed inputs are unchanged. Run `full` to generate the streams again.

### Three paper figures

The frozen [plotter](../paper/v7/manuscript/figures/make_figures.py) reads the v1.0.0 tables with `git show`, regardless of the current branch. The wrapper verifies the signed tag, writes three PDFs under `runs/plots-*/paper/` and compares each byte with the LaTeX inputs. It needs no simulation, TeX, APT download or raw observations.

~~~bash
uv sync --frozen --python 3.11.14
bash reproduce/run paper-figures
~~~

A source ZIP or tarball has no tag objects. To redraw from an unpacked copy, obtain a full clone containing v1.0.0 and follow the [standalone figure instructions](../paper/v7/manuscript/figures/README.md). Page 47 of the PDF points to [the original simulation guide](https://github.com/wufei-png/stochastic-rounding-feedback/blob/v1.0.0/reproduce/README.md). That version builds the earlier 42-page manuscript. Its [Figure 1](../evidence/validation-v1.0.0.pdf) and the [current Figure 3](../paper/v7/manuscript/figures/validation.pdf) have different layouts.

### Environment for the complete calculation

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

Use `bash reproduce/run MODE` for one row of this table. The [front end](run) and [experiment driver](experiments) call the versioned programs in their original locations. Every mode uses the root as its working directory. The full path is `demo → check → inputs → legacy → initial → finite → validation → compare → papers`. The single-task routes `airfoil`, `forecast`, `figures`, `paper-figures` and `tables` expose parts of that work separately.

| Mode | Read or compute | Result |
|---|---|---|
| `demo` | No installation or data, rational probabilities | B−L, L−F and B−F for both reads |
| `tables` | Exact example plus saved objectives, predictions and outcomes | [Numerical rows of Tables 1–4 and additional claims](../evidence/numbers.txt) checked against TeX by [tables.py](tables.py) |
| `check` | Full history and installed dependencies, no input downloads | Verify signatures, receipts, locks, paper and predictor sources. Run kernel tests and exact checks. Recalculate the policy arithmetic and historical scores, research table rows, enclosure, examples and figures. No new full endpoint batch. |
| `paper-figures` | Tagged v1.0.0 tables | Redraw and compare the paper PDFs in page order, pp. 16, 31 and 39. |
| `figures` | Saved and tagged tables | Run the paper redraw and compare the original three root and five finite PNGs plus v1.0.0 Figure 1 with the original plotters. |
| `airfoil` | One public archive and the initial kernel | Run the original 65,536 streams and check all 16 rows. Temporary arrays are discarded. |
| `inputs` | Eight UCI archives plus two installed diabetes files | Check raw data, generate and compare both external schedules and problem matrices. |
| `legacy` | Airfoil and Yacht archives | Build both historical predictors under `runs/history/`. Compare their selected output and the Airfoil rivals. See [scope](../history/README.md). |
| `forecast` | First-batch data, published calibration and frozen validation objectives | Recompute numerical predictions for all four batches without new simulation endpoints. The first two write `runs/prediction-only/` and `runs/finite-prediction/`. The others write `precalc/`. |
| `initial` | First-batch data and summaries | Forecast, simulate 46 jobs, score, audit and run 11 exploratory interventions. Write `runs/formal/` and `runs/channel/`. |
| `finite` | Run `initial` first for old endpoints | Forecast, simulate and score ten jobs. Rebuild calibration, mechanism checks, follow-ups and 24 + 10 reconstructions. Write `runs/finite/`, `runs/finite-dev/` and `runs/finite-extra/`. |
| `validation` | Two sets of frozen objectives | Forecast both rounds, run 34 + 27 jobs, score, check end states and reconstruct 1,037 mean and interval triples. Rebuild diagnostics and the moment pilot under `runs/validation/` and `runs/validation2/`. |
| `compare` | After `inputs`, `legacy`, `initial`, `finite` and `validation` | Inspect receipts and SHA-256 digests, compare regenerated files byte for byte, then repeat table, historical score, budget and original plot checks with regenerated values. Paper plots always read the signed tables, which the replay checks against regenerated data. |
| `papers` | Python 3, TeX, Poppler and the APT ZIP | Check all 27 assembled source files in a fresh directory, build and compare 48 rendered pages, caption locations and extracted text with the frozen PDF. |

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

After downloading and verifying the [release assets](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.1.2), clone the bundle instead of the URL. Keep the Git bundle intact. The large arrays are regenerated locally.

~~~bash
sha256sum -c SHA256SUMS
git clone --branch v1.1.2 stochastic-rounding-feedback-v1.1.2.bundle replay
cd replay
git -c gpg.ssh.allowedSignersFile="$PWD/reproduce/allowed_signers" verify-tag v1.1.2 v1.1.1 v1.1.0 v1.0.0
git -c gpg.ssh.allowedSignersFile="$PWD/reproduce/allowed_signers" verify-commit HEAD
~~~

For a fully offline run also prepare the pinned interpreter, package cache, build tools, [eight public ZIP files](../evidence/data.md) in `data/raw/` and the [APT ZIP](../paper/README.md) via `APT_ZIP`. Use `uv sync --offline --frozen --python 3.11.14` and run the same stages.

## Trust, failures and reruns

[record.py](record.py) uses the included [public keys](allowed_signers) for this invocation only. It requires the complete signed chain, the original 23 commits through `a51ee47` and the unchanged original research files other than the entry README. A shallow clone needs `git fetch --unshallow --tags`. For a full clone missing v1.0.0 use `git fetch origin tag v1.0.0`. The verifier targets an unmodified release. Local commits with a different key fail that test. To inspect the provenance directly, use

~~~bash
git -c gpg.ssh.allowedSignersFile="$PWD/reproduce/allowed_signers" log --reverse --format='%H %G? %GF %s'
git show --stat ce9bf77
git show c9f16dd:finite/results/receipt.json
~~~

Commits through v1.1.1 (`be55d8b`) are pinned to ED25519 `SHA256:HwYAdDENGV99kxXntC7NXzysw+alqqjNCSUrQOK/5JA`. Subsequent commits use RSA `SHA256:IqR8h4JxNGVHkyhI9fXVt9QIFNC9RKZt1i5IpyaGvpU`. Check both fingerprints against an independently trusted source if identity matters. A public key included in the clone supports consistency checks. The local Git order and receipts do not independently establish when the work happened.

Use one writer per checkout. The drivers write 20-second heartbeats to `runs/{formal,finite,validation,validation2}/latest.json`. Inspect the individual `attempt-*/` logs, failed stage and exit code. On interruption rerun the same mode. A completed job can be reused after its specification, binary and file hashes all match. Other jobs restart at their first stream. Do not pool partial runs, alter the locks or regenerate the seals. The original reduction step in `make all-results` writes its receipt under `runs/formal/`.

For the v1.1.2 check on emulated Linux x86-64, OpenBLAS auto-detected Nehalem. The last digits in `validation/enclosure.csv` then differed from the reference (maximum absolute difference 1.39 × 10⁻¹⁷, no change to the classification column). On a compatible x86-64-v3 CPU, run `OPENBLAS_CORETYPE=Haswell bash reproduce/run check` to reproduce the byte comparison used for this release.

Check errors at the earliest differing stage. The root numerical comparators allow small floating-point tolerances. The final replay check goes further and requires exact bytes for the research CSV and JSON pairs, endpoint digests and plots. Different compilers, architecture flags, libraries, fonts or renderers can affect that test. On an older x86-64 host, `ARCH=-march=x86-64 bash reproduce/run initial` allows a diagnostic build. Changing the instruction set can change a rounding decision. Preserve the mismatching files and compare distributions or entries before interpreting a difference.

For the binary layout and original stage-specific rules see [initial](../docs/RUN.md), [finite steps](../finite/RUN.md) and [validation](../validation/README.md). The validation raw files have `n` rows and `6d+3` little-endian binary64 entries per row in C order. They contain X and Y for L, B and F in that order, the two controls for L and F, and the predicted variance sum for the L discrepancy.
