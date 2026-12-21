# Which Errors Reveal State Feedback in Stochastic Rounding?

[Read the paper · PDF, 42 pages](paper/v7/rounding-visibility-revision-7-minor.pdf) · [LaTeX and build](paper/README.md) · [Research guide](RESEARCH.md) · [Claim index](evidence/index.md) · [Reproduce](reproduce/README.md) · [Cite](CITATION.cff)

**wufei · Author's extended research manuscript, revision 7 with minor corrections · December 2026.** The earlier sixth manuscript is under journal review. This independent research release carries no journal acceptance or publication status.

Can we generate rounding residuals along a deterministic path when the gradient actually reads a rounded state? In this quadratic recursion the answer depends on what we measure. The leading feedback term can appear in a paired path comparison, disappear when we optimally couple the terminal laws, or survive in distribution but cancel in a particular loss.

| Observation | What is compared | First possible nonzero coefficient at order $h^{3/4}$ |
|---|---|---:|
| Paired error | Terminal states driven by shared thresholds | 1 dimension |
| Distribution | Wasserstein distance after a fixed linear map | 3 dimensions |
| Export loss | Expected quadratic loss after independent rounding, with positive diagonal weights | 4 dimensions |

Here $h$ is the refresh interval. The thresholds in the last column concern the [fixed-system model](paper/v7/manuscript/sections/fixed.tex) as $h$ decreases at a fixed positive limiting horizon. A zero coefficient can hide a smaller error.

## Try four updates

With Python 3.10+ and no external packages, enumerate every possible rounding history with rational probabilities.

```sh
python3 examples/four_steps.py
```

**X** reads the residual at its own state. **Y** reads it at its scheme's pre-update deterministic reference and retains its own state in the drift. Compare two blocks of two updates with either baseline. Each row uses a fresh, independent final read.

| Baseline | Loss change in X | Loss change in Y | X change − Y change |
|---|---:|---:|---:|
| Two fresh large steps | −0.000837 | −0.001048 | +0.000211 |
| Four fresh microsteps | +0.003663 | +0.004666 | **−0.001004** |

Only the second row keeps the microstep size fixed. Y overstates the extra loss. Switch to stored states in the second half of the output and the gap in that row becomes **+0.000028**. [Change the parameters](examples/README.md) or [derive the probabilities](paper/v7/manuscript/sections/model.tex).

## Follow the evidence

* [How the question arose](history/README.md). On Airfoil two training schedules switch places when the final read changes. Earlier PocketRL summaries motivate the question. Neither observation isolates the X versus Y substitution.
* [Derivations and corrections](RESEARCH.md). Follow the three coefficients, the weak-link limit, a failed leading prediction in all 24 four-dimensional configurations, and the conditional variance correction that it prompted.
* [What transferred](evidence/index.md). The discrete RMS forecast met the 5% criterion in 45 regression configurations covering 33 distinct large-step settings. A later hybrid loss forecast failed its primary comparison. At a **post hoc** loss budget of 0.001 on red wine, Y would allow reuse while X would reject it. This example cannot estimate how often a decision changes.
* [Where the evidence ends](paper/README.md). The tagged study covers fixed quadratic objectives. Later research on nonlinear training and learned policies is outside this release.

## Reproduce on CPU

Use a full Git clone for the signed experiment record. Start with the [Linux prerequisites](reproduce/README.md). The short check uses the saved results. The full run downloads the public inputs and official APT styles, regenerates the four batches and figures, then compares the rebuilt paper with the reference PDF.

```sh
git clone --branch v1.0.0 https://github.com/wufei-png/stochastic-rounding-feedback.git
cd stochastic-rounding-feedback
uv sync --frozen --python 3.11.14
bash reproduce/run check
bash reproduce/run full
```

[Reproduction checks and limits](evidence/acceptance.md) · [Data and permissions](evidence/data.md) · [Original report](REPORT.md) · [中文说明](docs/CHINESE.md) · [有限步研究](finite/README.md) · [两轮验证](validation/README.md)

## Citation

Cite the [fixed release](https://github.com/wufei-png/stochastic-rounding-feedback/releases/tag/v1.0.0) with the manuscript status and version. [BibTeX](CITATION.bib) and [CFF](CITATION.cff) are supplied. The [author's AI note](paper/v7/manuscript/sections/ai-note.tex) covers the research manuscript. OpenAI Codex also assisted with the reading guide, software, release preparation and reproduction checks.
