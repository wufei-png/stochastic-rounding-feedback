# Running and auditing the study

Use a Linux x86-64 machine with Python 3.11, uv, GNU Make, GCC with OpenMP, GNU time at `/usr/bin/time`, and optionally tmux. The default target is x86-64-v3. On older CPUs set `ARCH=-march=x86-64` before make. Cross-platform last bits or individual threshold crossings may differ. Avoid fast math. The dependency lock targets Python 3.11. Use the commands from the clone root.

```bash
uv sync --frozen
make test
make quick
make figures
```

The quick run uses 128 sources per selected job, coarser subsets and 1,024 Gaussian paths. New streams use a different key range. Historical jobs use a prefix of the old streams. Inspect `runs/quick/tables/` for the file layout. These outputs have no evidential role. `make figures` reads committed full-run tables, never the quick estimates. `make predict` reproduces the full forecasts alone in `runs/prediction-only/`.

## Formal run

```bash
uv sync --frozen
make formal
```

For a detached batch use the following **instead** of the last command.

```bash
mkdir -p .local
tmux -S "$PWD/.local/batch.sock" new-session -d -s study -c "$PWD" 'bash scripts/batch.sh'
cat runs/formal/latest.json
```

The detached wrapper sets four OpenMP workers, single-threaded linear algebra and writes a timestamped console log and wrapper exit status. Check `status=complete`, `stage=complete`, a zero exit, the current attempt time and the summary tables. A running status alone is insufficient. The foreground target uses the same driver, with four threads by default unless OMP_NUM_THREADS is set. Do not run two writers in the same checkout. For a fresh run use a fresh clone. Keep at least 2 GiB free for simulation files and additional space for packages.

[The driver](../src/run.py) recompiles, runs tests, independently regenerates the prediction tables, checks source and input fingerprints, then runs the immutable schedule. One short-lived kernel process handles each row. The program never samples by wall time. Each source has a deterministic row and independent stream key. Output order is independent of the worker schedule. No GPU libraries are needed. Under `runs/formal/` find

* `latest.json` with a 20-second heartbeat, elapsed time and resource counters for completed children.
* One `attempt-*/` directory per launch containing stage logs, GNU time CPU and peak memory, exit events, and a traceback and unfinished files on failure.
* `raw/` with one ordered binary file and one receipt per job, including the binary, configuration and raw output hashes. These remain local. No raw fingerprints are needed from another machine.
* `forecast/` and `tables/` with the regenerated aggregates.

A nonzero exit or stale heartbeat requires investigation. First check the process, last stage and its error log. Preserve the directory. Correct technical faults under version control, rerun the same target in the same checkout and keep the same design. A completed file is reused only when its contents, input specification and binary all match the receipt. A failed or mismatched job restarts from source zero. The previous files are retained. Never pool interrupted work with an additional draw. The analysis reads the whole schedule after simulation. Generated outputs stay separate from tracked reference tables.

## Binary schema and checks

Read little-endian float64 in C order. For a row of [jobs.csv](../frozen/jobs.csv) the first axis is `n` independent streams. The dimension is the objective dimension. The `id` with two decimal digits selects the file.

* Yacht has axes source, period (1,16,32,64), update (1024,4096), arm (X,Y), coordinate.
* Airfoil has axes source, period (1,64,256,512,10000), update (1024,4160), value (state, native code), coordinate. Period 10000 means never refresh in training. The native code uses the threshold scheduled at index T, including a fresh draw at a block boundary.
* For the mesh jobs read consecutive pairs (X,Y) for large, block and fine. For dimensions 1 and 3 read only the large pair. Within a pair X precedes Y and each occupies d numbers.
* In the four-dimensional family insert three control sums after the large pair and three after the fine pair. See `arms` in [the analysis](../src/analyze.py). All simulation inputs are serialized by `spec` in [the design](../src/design.py).

[The tests](../src/check.py) use an independent long-double ceiling recursion and supplied uniform sequences. They include negative coordinates, exact ties, crossing several cells, the common-threshold two-point moments, enumerated scalar block and fresh laws, and corner enumeration of conditional loss. [Continuous calculations](../src/theory.py) check kernel derivatives against a matrix Fréchet derivative, and the covariance ODE against quadrature. The historical replay adds a many-stream check against saved aggregate outputs. These tests do not certify every threshold decision on every platform.

## Verification and supplemental work

```bash
make verify
make formal
make compare
make audit
make explore
```

`make verify` checks the released fingerprints and core identities without downloading data. `make compare` runs the binning and receipt step on the completed formal files, then compares the regenerated CSVs with the released tables. The comparison tolerance is a strict numerical replay check, not an inferential test. `make audit` regenerates the independent extended-precision spot checks and exact scalar calculation. `make explore` uses the completed formal streams and builds the separate channel intervention. For a detached supplemental run, use `tmux -S "$PWD/.local/channel.sock" new-session -d -s extra -c "$PWD" 'bash scripts/channel.sh'` followed after its zero exit by `make explore`. The receipt check reuses completed channel simulations. Outputs are in `runs/formal/exploration/`, `runs/formal/audit.csv` and `runs/channel/`. `make all-results` runs all these stages starting with the formal batch and plots its regenerated scheduled tables in `runs/formal/figures/`.

For the 1D check, X stays within [0,1]. Write $X_k-1/2=h l/2=z$. The integer l moves up with probability $1/2-z$ and down with probability $1/2+z$. Propagate this probability vector and the squared gap moment by $D_{k+1}=(1-h)^2D_k+h^2 E[|z|-z^2]$ from zero. This exact finite-sum calculation uses floating-point arithmetic and no sampling. It also checks the use of **common** thresholds. [Audit results](../results/audit.csv)

The optional archive reduction is for provenance only. The released pipeline does not use the old per-source files. Historical settings can be regenerated from the public inputs, and the old forecast numbers are compared after estimation. The private policy study can be reanalyzed only from its aggregate inputs.
