# How to check the reproduction

[CPU runbook](../reproduce/README.md) · [Claims](index.md) · [Release and run receipt](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.0.0)

The release includes a separate `reproduction.json` with the test revision, run status, per-batch counts, prediction digests and timings. The receipt records a computational replay by OpenAI Codex on the author's machine. Repeating the same random streams adds no evidence about new objectives. External peer review is separate.

## What to expect from a fresh clone

On Linux x86-64-v3 with six physical cores, allow roughly half an hour for the CPU run, plus setup and downloads. A previous replay of the numerical stages took about 21 minutes. The reference environment used CPython 3.11.14, GCC 11.4, the [pinned packages](../uv.lock), four or six OpenMP threads with single-threaded BLAS, TeX Live 2026 and Poppler 22.02. Exact binary agreement can depend on compiler, library and rendering versions.

| Stage | Check |
|---|---|
| `demo` | Fresh final read gives +0.000210974 at fixed refresh interval and −0.001003540 at fixed microstep. With a stored-state read the latter becomes +0.000027998. |
| `check` | The [signed history](index.md#signed-order), 198 unchanged files from the experimental baseline, four locks and receipts, saved research tables, exact short examples, policy arithmetic and nine figures are checked. |
| `inputs` and `legacy` | Compare [eight UCI archives](archives.sha256), installed diabetes inputs and the validation objectives. Match six Airfoil and 54 Yacht forecast rows. The historical linear Airfoil rival differed by at most 3.47 × 10⁻¹⁷ in the packaging test, within its 10⁻¹² tolerance. |
| `initial`, `finite`, `validation` | Run 46 + 10 + 34 + 27 scheduled jobs and 11 exploratory interventions. Read the four `runs/*/latest.json` records for completion. No original endpoint arrays are needed. |
| `compare` | Match 72 CSV/JSON files byte for byte, [67 retrospective endpoint digests](earlier-replay.sha256) and the original [34](../validation/results/raw.csv) and [27](../validation/v2/results/raw.csv) validation hashes. Check 578 + 459 reconstructed mean and interval triples, [table calculations](numbers.txt), [historical scores](legacy.txt), eight PNGs and [Figure 1](../paper/v7/manuscript/figures/validation.pdf). |
| `papers` | Compare the 23-file assembled source with its manifest, check the bibliography, compare extracted layout text and all 42 page renders. Check the frozen PDF itself by [SHA-256](../paper/v7/SHA256SUMS). |

## Failure boundaries

* A shallow checkout or source ZIP cannot establish the signed order. Use a complete clone or the [bundle route](../reproduce/README.md#replaying-offline). The included key verifies consistency. Independently confirm its fingerprint if identity is material.
* The initial isolated environment could not resolve its DNS configuration because the target of a resolver symlink was hidden. Mounting the target read-only allowed downloads from an empty cache. Archive digests and scientific code were unchanged.
* An independent [Airfoil check](../examples/airfoil.py) uses 65,536 paired streams. The four reversals concern the terminal read. For the feedback question, hold the read fixed and change where the training residual is evaluated.
* [What failed scientifically](../RESEARCH.md#what-survived-external-testing) includes the leading loss forecasts and the primary hybrid comparison. Passing these software checks reproduces those failures. The red-wine decision budget is retrospective. The policy example starts at aggregate inputs.
