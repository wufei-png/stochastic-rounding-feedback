# Reproducing the figures

The three vector PDFs are included for LaTeX. The accompanying `make_figures.py`
redraws all three from the [experiment repository at version 1.0.0](https://github.com/wufei-png/stochastic-rounding-feedback/tree/v1.0.0).
The script checks that the tag resolves to commit
`8ba615219d46842abb7672ee1b0ace22985fcb04` and reads the saved tables from
that commit with `git show`. The working tree of the clone can be on any branch.

## Redraw and compare

Run these commands from this directory. Set `repo` to a Git clone containing
tag `v1.0.0`. The commands create a temporary environment and leave the
clone and supplied PDFs untouched.

~~~sh
repo=/path/to/stochastic-rounding-feedback
work=$(mktemp -d)
git -C "$repo" archive v1.0.0 pyproject.toml uv.lock | tar -x -C "$work"
(cd "$work" && uv sync --frozen --python 3.11.14)
MPLCONFIGDIR="$work/mpl" "$work/.venv/bin/python" make_figures.py \
    --repo "$repo" --output-dir "$work/redrawn"
cmp geometry.pdf "$work/redrawn/geometry.pdf"
cmp weak-link.pdf "$work/redrawn/weak-link.pdf"
cmp validation.pdf "$work/redrawn/validation.pdf"
~~~

Omit `--output-dir` to write beside the script. The byte comparisons use
Matplotlib 3.10.8 and its bundled STIX fonts. Other renderers or platforms
may produce different bytes. No simulation is required.

## Data and scales

The first two figures use \(h=1/N\). The results tables already express
estimates and interval endpoints in units of \(h^{3/4}\). The script checks
`frozen/jobs.csv`, the unscaled predictions in `frozen/predictions.csv`
and the paired numerical integration in `frozen/curve.csv`.

1. **Fixed reference** (`geometry.pdf`). In `results/geometry.csv`, `one`,
   `three` and `family` give dimensions 1, 3 and 4. The fields `sync`,
   `normal` and `risk` give synchronous RMS, the lower bound on joint
   \(W_2\) and the signed loss gap after independent final rounding.
   The `pred_` fields supply the limiting coefficients. The one-dimensional
   projection and gap vanish exactly. Panels (d) and (e) are schematics
   drawn in the script. The perpendicular in (d) uses equal axis scales.
   In (e) a zero fourth coordinate gives \(q_4=0\), so \(q_3-q_2=1\)
   yields \(X_{k+1,4}=\eta/4\) at zero direct input.
2. **Weak input** (`weak-link.pdf`). In `results/family.csv` divide
   `adj_large` by `xi_target` and `adj_gamma` by `gamma_target`. The latter
   estimate subtracts `adj_fine` from `adj_block` at fixed microstep.
   The two panels use all 24 admissible configurations. At \(c=0\) the
   five large-step observations also appear in Figure 1(c). The script
   checks the shared estimates and both endpoints. The right-hand columns
   give the ratios at \(N=65536\), to three significant figures.
   The decomposition in Section 10.1 uses `finite/frozen/history.csv`
   in units of \(h\), with the contribution of coordinates 2 and 3 in `D23`.
3. **Second validation round** (`validation.pdf`). The script matches the
   27 configurations in `validation/v2/frozen/predictions.csv` to
   `validation/v2/results/outcomes.csv` and `validation/v2/results/score.csv`.
   For RMS forecast \(f\), estimate \(v\) and interval \([l,u]\), panel (a)
   plots \(100(f/v-1)\) with endpoints \(100(f/u-1)\) and \(100(f/l-1)\).
   Panel (b) multiplies the signed estimate of \(\Gamma\), its interval
   and the local and hybrid forecasts by \(10^6\). Vertical offsets
   separate symbols for the same configuration. The original validation
   plot in the [release guide](https://github.com/wufei-png/stochastic-rounding-feedback/blob/v1.0.0/reproduce/README.md)
   uses the same data with an earlier layout and numbering.

Figures 1 and 2 use pointwise 95 per cent simulation intervals. Figure 2
divides both endpoints by the same fixed positive forecast as the estimate.
The script reports the largest relative half-widths and, separately, the
minimum lower endpoint relative to the forecast after the integration
sensitivity check. Figure 3 uses simultaneous 95 per cent intervals
within each target. The plotted intervals describe simulation uncertainty.
