# How to check the reproduction

[CPU runbook](../reproduce/README.md) · [Claims](index.md) · [Release and run receipt](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.1.0)

## What the receipts cover

The [v1.1.0 receipt](https://github.com/wufei-png/stochastic-rounding-feedback/releases/download/v1.1.0/reproduction.json) separates the 45-page manuscript checks from the numerical replay. The signed v1.0.0 tables are the inputs to the three new paper plots. Their [checksums](../paper/v7/SHA256SUMS) identify the supplied PDFs. The independent build comparison uses extracted text and page images because compilation dates can change PDF bytes.

The [v1.0.0 receipt](https://github.com/wufei-png/stochastic-rounding-feedback/releases/download/v1.0.0/reproduction.json) records the earlier full run with the 42-page paper and the nine original plots. These computational checks were performed by OpenAI Codex on the author's machine. Repeating random streams adds no observations on new objectives. External peer review is separate.

## What to expect from a fresh clone

On Linux x86-64-v3 with six physical cores, allow roughly half an hour for the CPU run, plus setup and downloads. A previous replay of the numerical stages took about 21 minutes. The reference environment used CPython 3.11.14, GCC 11.4, the [pinned packages](../uv.lock), four or six OpenMP threads with single-threaded BLAS, TeX Live 2026 and Poppler 22.02. Exact binary agreement can depend on compiler, library and rendering versions.

| Stage | Check |
|---|---|
| `demo` | Fresh final read gives +0.000210974 at fixed refresh interval and −0.001003540 at fixed microstep. With a stored-state read the latter becomes +0.000027998. |
| `check` | The [signed history](index.md#signed-order), 198 unchanged files from the experimental baseline, four locks and receipts, saved research tables, exact short examples, policy arithmetic and nine original research plots are checked alongside the three manuscript figures. |
| `inputs` and `legacy` | Compare [eight UCI archives](archives.sha256), installed diabetes inputs and the validation objectives. Match six Airfoil and 54 Yacht forecast rows. The historical linear Airfoil rival differed by at most 3.47 × 10⁻¹⁷ in the packaging test, within its 10⁻¹² tolerance. |
| `initial`, `finite`, `validation` | Run 46 + 10 + 34 + 27 scheduled jobs and 11 exploratory interventions. Read the four `runs/*/latest.json` records for completion. No original endpoint arrays are needed. |
| `compare` | Match 72 CSV/JSON files byte for byte, [67 retrospective endpoint digests](earlier-replay.sha256) and the original [34](../validation/results/raw.csv) and [27](../validation/v2/results/raw.csv) validation hashes. Check 578 + 459 reconstructed mean and interval triples, [table calculations](numbers.txt), [historical scores](legacy.txt), eight PNGs and [v1.0.0 Figure 1](validation-v1.0.0.pdf). |
| `paper-figures` | Read 15 geometry and 24 weak-input rows (five shared) plus the 27 second-round cases from v1.0.0. Compare [Figures 1–3](index.md#figures-and-tables) byte for byte. |
| `papers` | Compare 25 author files and two separately fetched APT files with the assembled manifest. Check 25 bibliography entries, layout text and all 45 page renders at 1,152 pixels on the long edge. Check the frozen PDF itself by [SHA-256](../paper/v7/SHA256SUMS). |

## Failure boundaries

* A shallow checkout or source ZIP cannot establish the signed order. The manuscript build needs no history, but its figure redraw needs the v1.0.0 tag. Use a complete clone or the [bundle route](../reproduce/README.md#replaying-offline). The included key verifies consistency. Independently confirm its fingerprint if identity is material.
* If the APT download fails, supply the [verified official ZIP](../paper/README.md#build-and-check-the-paper-alone) via `APT_ZIP`. A different archive or changed style file stops the build.
* An independent [Airfoil check](../examples/airfoil.py) uses 65,536 paired streams. The four reversals concern the terminal read. For the feedback question, hold the read fixed and change where the training residual is evaluated.
* [What failed scientifically](../RESEARCH.md#what-survived-external-testing) includes the leading loss forecasts and the primary hybrid comparison. Passing these software checks reproduces those failures. The red-wine decision budget is retrospective. The policy example starts at aggregate inputs.
