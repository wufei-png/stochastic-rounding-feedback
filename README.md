# Which Errors Reveal State Feedback in Stochastic Rounding?

[**Download the paper · 48 pages**](https://raw.githubusercontent.com/wufei-png/stochastic-rounding-feedback/main/paper/v7/Which-Errors-Reveal-State-Feedback-in-Stochastic-Rounding.pdf) · [Read on GitHub](paper/v7/Which-Errors-Reveal-State-Feedback-in-Stochastic-Rounding.pdf) · [LaTeX](paper/README.md) · [Figures and tables](evidence/index.md#figures-and-tables) · [Reproduce](reproduce/README.md) · [Cite](CITATION.bib) · [中文](README.zh-CN.md)

**wufei · Author manuscript · [v1.1.1](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.1.1) · 23 December 2026.** At release, the sixth manuscript was under review. The journal had yet to receive this revision. No acceptance or journal publication is implied. [Rights and data sources](evidence/data.md#scope-of-the-release)

This revision sharpens the English and updates the abstract and pagination. The [45-page edition](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.1.0) shares the original release filename with v1.1.1. The **48-page** PDF is 608,906 bytes and has SHA-256 `b2f139f68603a36dff0dc145ae6c769a289ae85c7a2a54cd4b31a99919aaa6e7`.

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
| Wasserstein distance of terminal laws | 3 | [Figure 1, p. 16](paper/v7/manuscript/figures/geometry.pdf) shows a finite-step lower bound from the support of Y |
| Expected loss after independent final rounding | 4 | [Figure 2, p. 31](paper/v7/manuscript/figures/weak-link.pdf) shows how far the leading prediction falls short on finite meshes |

**The example in the abstract.** At 65,536 steps with fresh thresholds, increasing the weak input from $c=0$ to $c=1$ reduced the estimated loss gap by 57.67%. Its ratio to the leading prediction rose from 1.69 to 13.6. [Figure 2(a)](evidence/index.md#figures-and-tables) uses the fresh large-step gap. Panel (b) measures the error in the cost of reuse.

A vanishing coefficient leaves room for smaller errors. [Figure 3, p. 39](paper/v7/manuscript/figures/validation.pdf) compares two forecast targets. Across both validation rounds the discrete RMS calculation passed the 5% test in 45 regression configurations covering 33 distinct large-step settings. Forecasting loss was harder. The hybrid missed its primary comparison. A [post hoc red-wine budget](RESEARCH.md#when-would-this-change-a-decision) leads to opposite decisions in X and Y.

[Research guide and failed forecasts](RESEARCH.md) · [Claim-by-claim evidence](evidence/index.md) · [Original report](REPORT.md) · [Historical motivation](history/README.md)

## Check the paper on CPU

Use a full clone. The redraw reads the signed [v1.0.0](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.0.0) experiment tables. That release retains the 42-page manuscript and the original plots. The inputs, predictions, scores and simulation results are unchanged. The [previous replay receipt](https://github.com/wufei-png/stochastic-rounding-feedback/releases/download/v1.1.0/reproduction.json) covers the four simulation batches. The [current receipt](https://github.com/wufei-png/stochastic-rounding-feedback/releases/download/v1.1.1/reproduction.json) covers the revised paper and checks against the saved evidence.

```bash
git clone --branch v1.1.1 https://github.com/wufei-png/stochastic-rounding-feedback.git
cd stochastic-rounding-feedback
git -c gpg.ssh.allowedSignersFile="$PWD/reproduce/allowed_signers" verify-tag v1.1.1 v1.1.0 v1.0.0
git -c gpg.ssh.allowedSignersFile="$PWD/reproduce/allowed_signers" verify-commit HEAD
(cd paper/v7 && sha256sum -c SHA256SUMS)
bash reproduce/run tables | cmp - evidence/numbers.txt
uv sync --frozen --python 3.11.14
bash reproduce/run paper-figures
bash reproduce/run papers
```

The table check uses standard Python 3.10+ and also tests the numbers in the abstract. The three-figure redraw needs Git and the locked Python environment. The [paper build](paper/README.md) uses TeX Live, Poppler and two separately obtained APT files. The figures are already included for typesetting. See the [CPU instructions](reproduce/README.md) for prerequisites, the offline bundle, all nine original research plots and the full 117-job replay. [What was checked](evidence/acceptance.md)

## Citation

wufei (2026). *Which Errors Reveal State Feedback in Stochastic Rounding?* Author manuscript, version 7, 48 pages. [Release v1.1.1](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.1.1). [BibTeX](CITATION.bib) · [CFF](CITATION.cff)

See the [author's AI note](paper/v7/manuscript/sections/ai-note.tex). OpenAI Codex also assisted with the reading guides, software, release preparation and reproducibility checks.
