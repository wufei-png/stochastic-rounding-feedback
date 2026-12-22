# Which Errors Reveal State Feedback in Stochastic Rounding?

[**Download the paper · 45 pages**](https://github.com/wufei-png/stochastic-rounding-feedback/releases/download/v1.1.0/Rounding-Visibility-v7.pdf) · [Read on GitHub](paper/v7/Rounding-Visibility-v7.pdf) · [LaTeX](paper/README.md) · [Figures and tables](evidence/index.md#figures-and-tables) · [Reproduce](reproduce/README.md) · [Cite](CITATION.bib) · [中文](README.zh-CN.md)

**wufei · Author manuscript · [v1.1.0](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.1.0) · 23 December 2026.** At release, the sixth manuscript was under review. The journal had yet to receive this revision. No acceptance or journal publication is implied. [Rights and data sources](evidence/data.md#scope-of-the-release)

## Four updates, two answers

Does a simpler noise model overstate the cost of reusing rounding thresholds? Keep the training histories fixed. Change only how you read the final state.

| Final read | Extra loss in X | Extra loss in Y | Error in the predicted cost, X − Y |
|---|---:|---:|---:|
| Stored state | +0.002149 | +0.002121 | **+0.000028** |
| Rounded once with a fresh draw | +0.003663 | +0.004666 | **−0.001004** |

X evaluates each rounding residual at its current state. Y evaluates it on the deterministic discrete path while keeping its own state in the drift. In both rows we compare reusing a threshold vector for two updates with drawing a fresh one at every update, at the same step size. Reuse costs more in both models. Y first understates that cost, then overstates it.

Enumerate all paths with rational probabilities in Python 3.10+ using only the standard library.

```sh
python3 examples/four_steps.py
```

Read the **B − F** line for each final read. **B − L** changes the baseline to two fresh large steps, keeping the time between draws fixed. [Try other parameters](examples/README.md) · [Derivation and Table 1, pp. 5–6](paper/v7/manuscript/sections/model.tex)

## What survives a change of observation?

For a fixed quadratic model at a finite positive limiting horizon, let $h$ be the time between draws. The smallest dimensions admitting a nonzero feedback coefficient at order $h^{3/4}$ depend on the observation. Here the evaluation loss is the training objective.

| Observation | Minimum dimension | Where to look |
|---|---:|---|
| Terminal error under shared draws | 1 | [Theorem 3.1, p. 7](paper/v7/manuscript/sections/fixed.tex) |
| Wasserstein distance of terminal laws | 3 | [Figure 1, p. 15](paper/v7/manuscript/figures/geometry.pdf) shows a finite-step lower bound from the support of Y |
| Expected loss after independent final rounding | 4 | [Figure 2, p. 29](paper/v7/manuscript/figures/weak-link.pdf) shows how far the leading prediction falls short on finite meshes |

A vanishing coefficient leaves room for smaller errors. [Figure 3, p. 37](paper/v7/manuscript/figures/validation.pdf) compares two forecast targets. Across both validation rounds the discrete RMS calculation passed the 5% test in 45 regression configurations covering 33 distinct large-step settings. Forecasting loss was harder. The hybrid missed its primary comparison. A [post hoc red-wine budget](RESEARCH.md#when-would-this-change-a-decision) leads to opposite decisions in X and Y.

[Research guide and failed forecasts](RESEARCH.md) · [Claim-by-claim evidence](evidence/index.md) · [Original report](REPORT.md) · [Historical motivation](history/README.md)

## Check the paper on CPU

Use a full clone. The redraw reads the signed [v1.0.0](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.0.0) experiment tables. That release retains the 42-page manuscript and the original plots. The inputs, predictions, scores and simulation results are unchanged.

```bash
git clone --branch v1.1.0 https://github.com/wufei-png/stochastic-rounding-feedback.git
cd stochastic-rounding-feedback
(cd paper/v7 && sha256sum -c SHA256SUMS)
bash reproduce/run tables | cmp - evidence/numbers.txt
uv sync --frozen --python 3.11.14
bash reproduce/run paper-figures
bash reproduce/run papers
```

The table check uses standard Python. The three-figure redraw needs Git and the locked Python environment. The [paper build](paper/README.md) uses TeX Live, Poppler and two separately obtained APT files. The figures are already included for typesetting. See the [CPU instructions](reproduce/README.md) for prerequisites, the offline bundle, all nine original research plots and the full 117-job replay. [What was checked](evidence/acceptance.md)

## Citation

wufei (2026). *Which Errors Reveal State Feedback in Stochastic Rounding?* Author manuscript, version 7, 45 pages. [Release v1.1.0](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.1.0). [BibTeX](CITATION.bib) · [CFF](CITATION.cff)

See the [author's AI note](paper/v7/manuscript/sections/ai-note.tex). OpenAI Codex also assisted with the reading guides, software, release preparation and reproducibility checks.
