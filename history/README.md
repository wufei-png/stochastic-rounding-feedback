# Before the manuscripts

The two regression experiments asked whether a refresh choice could be priced before simulating the discrete endpoints. They came after the policy observations and before the submitted theory. Both datasets were already familiar when the later numerical tests were designed. The experiments have different targets. Treating their scores as two evaluations of one predictor would erase the reason for changing the model.

## Evidence in chronological order

| Evidence | What can be reconstructed | What remains outside |
|---|---|---|
| PocketRL 11A, 21/24 and 26D | [Four reduced inputs](../docs/SOURCES.md#development-evidence-and-reuse) at `aa089ae` and [aggregate arithmetic](../src/practice.py). `bash reproduce/run check` rebuilds four tables. | Written policies, positions, logits, gradients, training and the original guard calculation. |
| Airfoil, 19 December 2026, Shanghai time | Original pre-outcome [forecast code](airfoil/), four rivals, public zip, deterministic split, original source schedule and paired export and scheduled-code scores. | The original separate diagonal-training simulations, full contact-event logs, other auxiliary tests and administrative records. |
| Yacht, later on 19 December | Original pre-outcome [forecast code](yacht/), public zip, original streams, both chains across all periods and windows, the selected forecasts and tolerances. | Original binary archives, unselected auxiliary scoring and private notes. |
| Submitted theory, then coefficient recheck | [Manuscript 6](../paper/README.md) and [Yacht checkpoint](../inputs/yacht_check.csv). The comparison with the synchronous coefficient on Yacht was retrospective. | The checkpoint is an aggregate cross-check. The kernel generates terminal states without it. |
| After submission | A new [protocol](../PROTOCOL.md), [duration test](../finite/PLAN.md), [structure and regression test](../validation/PLAN.md) and [second holdout](../validation/v2/PLAN.md). | See [the evidence order](../evidence/index.md#signed-order) for which prior results informed each change. |

The earlier local hash records identify versions without independent timestamping. The nine computational source files were checked against their original pre-outcome manifests and imported verbatim. [Selected source digests](SHA256SUMS) can be verified in this repository. The additional [Airfoil rival table](airfoil/rivals.csv) selects only the six full-objective rows used for primary scoring. The archive manifests themselves and unrelated materials stay outside the reproduction path.

| Historical object | SHA-256 at origin |
|---|---|
| `rounding-refresh-prediction/sealed/HASHES.pre` | `66ace7da42b1ae50fdfd3522d99b0f7084bf13df721489367a3b160fb891d557` |
| `sealed/predictions.csv` | `e1ffcef62d5fd8bf845a7320427311749e45d4ea18c184f308956c3b454f1f4b` |
| `sealed/scrambles.csv` | `f431298c4b290acc19767eacdcf20743ffcb909946fe96ab62b3666ceec77364` |
| `sealed/baselines.csv` | `7b8384f8adc963400708bc1ff22ba6a3fe641d263fa1b1670ddf35a078f44f6a` |
| `rounding-block-law/FROZEN.sha256` | `f7fb274d455b9695bb261d3f5f14e7454a07b9f8b527bf60d8d193a3c8e06964` |
| `pre/points.csv` | `8f9b3ec5fbc309a292b6efbdb31622bbac6557729bc64270bda212ccbd4684eb` |

## Airfoil measures a change within X

Use the training curvature H, its diagonal D and grid width 0.25. The [preprocessor](airfoil/prepare.py) fits only the 1,202 training rows. The [forecast](airfoil/predict.py) approximates the reused path by a continuous trajectory that changes velocity at quantizer boundaries. The [contact integrator](airfoil/flow.cpp) resolves crossings and coordinates that remain on a boundary. There are 16 scrambled Sobol replicates of 4,096 points per setting. The fresh reference uses Gaussian variance propagation. A [scalar mass calculation](airfoil/scalar.cpp) supplies the diagonal baseline. The other rivals are zero, linear propagation of deterministic-path residuals with within-block covariance, and a scalar continuous flow.

The historical training estimate is the mean of the 16 H scrambles per cell and sensitivity is three times their sample standard deviation divided by four. The saved `test` forecast uses the training curvature minus the ridge and the linear term $-0.05a$ at the minimizer. Actual held-out performance uses the 301 remaining rows. The two are deliberately distinct. The original windows overlap. At 4,160 steps, periods 256 and 512 leave a 64-step partial block.

The primary export intervals use a six-comparison adjustment. For held-out or native reads and the fixed-threshold comparison the adjustment covers 1,024 comparisons. In the six training comparisons the mean absolute error was 0.00004085. The smallest lower improvement after the integration allowance was 0.00303449 against a required 0.0005. Transfer errors were clearly above 0.001 at (1,024, 512), (4,160, 256) and (4,160, 512). The never-refreshed contrast, coded 10000, has no entry in that six-row forecast table. Its reversal is auxiliary. [Recomputed scores](../evidence/legacy.txt)

## Yacht separates X and Y

[Read and standardize all 308 rows](yacht/data.py). Within each block the Y residuals are functions of one uniform per coordinate. Sort the deterministic phases, partition the unit interval, then combine the independent contributions across blocks and coordinates. The [exogenous calculation](yacht/exo.py) computes the covariance and uses [4,096 Fourier modes](yacht/fourier.cpp) for the periodic export correction. [Checks](yacht/verify_pre.py) include an independent covariance identity and quadrature.

The [response model](yacht/response.py) adds a drift $D$ from threshold crossings and a variance correction $V_R$. With $E$ denoting predicted $\Delta_Y$, the four retained approximations to $\Delta_X$ are

| Label | Prediction | Meaning |
|---|---|---|
| P | $E+D+V_R-V_1$ | Multivariate crossing drift, averaging over adjacent codes of the other inputs |
| S | $E+D_{\rm scalar}+V_R-V_1$ | Replace the other codes in the drift by their deterministic values |
| S0 | $E+D_{\rm scalar}$ | Omit the variance difference |
| E | $E$ | Exogenous change alone |

Subtract $E$ to forecast $\Gamma$. The symbol P here is a predictor name. In the later validation tables P denotes a reused **scheme**. The original allowances for $\Gamma$ were 0.000002 for P/S/S0 and zero for E, for $\Delta_X$ 0.000012 and 0.000010 respectively, and for $\Delta_Y$ 0.000010 for E. They widen the endpoint error bounds. The 72-comparison adjustment and extra $10^{-9}$ apply to the observation intervals for nontrivial reused contrasts.

P's mean absolute error on $\Gamma$ was 0.000835. Its worst error exceeded 0.002. Improvements over S and S0 were 0.000021 and 0.000115, both short of 0.0005. Retaining only the average error against a 0.001 per-cell tolerance would misrepresent that result. [All 54 selected scores](../results/yacht_scores.csv)

**A check available before any draw.** For forecasts $p$ and $s$ and any observation $z$, the reverse triangle inequality gives $|s-z|-|p-z|\le |s-p|$. Average over the six configurations to bound the possible gain of P over either scalar rival. With the historical point forecasts these ceilings were 0.00002134 and 0.00016249, both below the required 0.0005. This limitation was identified before measuring Yacht. More streams at these settings could narrow an interval but could never produce the required separation.

~~~bash
python3 - <<'PYTHON'
import csv
from statistics import mean
with open("inputs/yacht_forecasts.csv") as source:
    p = {(r["T"], r["R"], r["model"]): float(r["prediction"])
         for r in csv.DictReader(source) if r["target"] == "Gamma"}
for rival in ("S", "S0"):
    bound = mean(abs(p[t, r, "P"] - p[t, r, rival]) for t, r, m in p if m == "P")
    print(rival, f"{bound:.8f}")
PYTHON
~~~

## Replay from the clone root

~~~bash
uv sync --frozen
bash reproduce/run legacy
.venv/bin/python history/score.py
~~~

[The adapter](rebuild.py) obtains and checks the two public inputs, builds into unique subdirectories under `runs/history/` and regenerates the six Airfoil and 54 Yacht rows plus the six Airfoil baseline rows. It compares all keys and numerical columns with [the saved forecasts](../inputs/) or [rivals](airfoil/rivals.csv), absolute tolerance $10^{-12}$. The original predictors used Python 3.10.12, NumPy 2.2.6 and SciPy 1.15.3. Replay uses the main lock. Last-bit differences in the historical linear baseline are recorded in [acceptance](../evidence/acceptance.md).

[The scorer](score.py) defaults to signed forecasts and outcomes. For a new calculation of endpoints run `bash reproduce/run initial`, then `.venv/bin/python history/score.py --replay` to score the regenerated forecasts against the regenerated measurements. The root [analysis](../src/analyze.py) independently scores using the signed historical inputs. The current kernel implements the selected historical stream semantics. Neither entry requires a copy of the original private working directories or a fresh PocketRL run.
