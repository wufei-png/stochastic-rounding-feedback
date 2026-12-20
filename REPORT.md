# Which rounding discrepancies survive observation?

A numerical companion to *Pathwise, Distributional and Risk Errors in Stochastic Rounding with State Feedback*. Post-submission study, 20 December 2026. [Protocol](PROTOCOL.md) · [Mathematical details](docs/METHODS.md) · [Table guide](docs/TABLES.md) · [Reproduction](docs/RUN.md)

## 1. An observation that motivated the question

At a fixed update of an earlier policy-learning experiment, halving the matrix step barely changed the mean distance to the old policy. Did the two candidates themselves behave similarly? That is a different measurement, and the answer was sensitive to the forward calculation.

Call the old policy P, the half-step candidate H and the original step A. The candidates used actual written weights and the same small-parameter update. In each of two already seen pilots, 4,096 historical prefix positions from 128 responses at update six were compared with inverse inclusion weighting. Both HF conditions used the same visible values for each policy, the same prefixes, shapes and MATH attention backend. The FP32 condition promoted the stored values. Each precision supplied its own probability distributions. In units of the historical budget $B=0.0002$ nat per action, define

$$
S=[D(P\Vert A)-D(P\Vert H)]/B,\qquad D_{HA}=D(H\Vert A)/B .
$$

D averages conditional KL on the old prefixes. Positive S favors H on distance to P alone. $D_{HA}$ measures disagreement between the two candidates at those prefixes. Neither measures divergences between freely generated sequences.

| Pilot and HF precision | P to A / B | P to H / B | S with guard | Direct H to A / B |
|---|---:|---:|---:|---:|
| 1 FP32 | .00548 | .00142 | +.00405 ± .00062 | .00154 |
| 1 BF16 | 1.46077 | 1.28260 | +.17817 ± .14966 | 1.37533 |
| 2 FP32 | .00651 | .00171 | +.00479 ± .00095 | .00172 |
| 2 BF16 | 1.44719 | 1.46300 | −.01581 ± .11364 | 1.32456 |

The paired increases in direct KL were **1.37379 B and 1.32283 B** (0.00027476 and 0.00026457 nat). Even subtracting the historical paired guards gives 1.22446 and 1.21524 B, well above the old .10 B threshold. The smallest leave-one-question-out increases were 1.320 and 1.232 B. Equal-question and equal-response weighting also preserved the sign. These guards cover position sampling conditional on the pilot material. The pilots shared a question set. A deleted question does not produce a new trajectory.

**How strong is the ranking claim?** Pilot 1 still favored H under HF BF16. Pilot 2 reversed at the point estimate, but its BF16 guard includes zero. Both candidates were below budget in FP32 and above it in BF16 by their mean readings. There was no within-precision split in acceptability. The old joint criterion required small absolute S (below .25 with guard) together with direct KL above .50 with guard. HF BF16 was unresolved on pilot 1 and passed on pilot 2. In archived vLLM BF16, S was −.08156 and −.02014, both guarded ranges spanning zero, with both joint criteria passing. Switching execution stacks also changes other implementation details.

A separate [four-update development sweep](results/steps.csv) on one training path supplies a concrete point reversal at update 1. FP32 saved .0003658 B, BF16 cost .04163 B. The other three updates favored H by the mean at both precisions. At update 16 the BF16 net change was −.40% of the original KL despite a 77.44% mean absolute positionwise change. A separate, larger-step comparison also challenges a universal nominal step-square rule. Over four updates the geometric predicted multiplier was 28.47, versus 27.52 for continuous FP32 matrix steps, 57.26 after full writeback evaluated in FP32, 1.27 with HF BF16 and 1.31 with vLLM. That comparison uses different candidates from H and A. [Shape data](results/shape.csv)

One useful distinction from the [first-write diagnostic](results/writeback.csv) is that only about .49–.50% of visible coordinates changed. A signed frozen-gradient inner product retained 12–16% of its proposal value in the visible displacement and about 100% in a reconstruction including the remainder. The forward calculation did not read that reconstruction. This diagnostic establishes no later recovery.

These are [aggregate recalculations](results/precision.csv). The archived guards, weighted KL means and deletion extrema are inputs. This study had no position-level logits, GPU replay or new policy training. It did not intervene on a threshold refresh law, feedback evaluation point, optimizer, individual kernel, future sampling or learning outcome in those pilots. BF16 execution does not implement the independent uniform model below. The model studies the consequence of changing the observation. It makes no quantitative prediction for policy KL.

## 2. A controlled change in the gradient read

Consider full-batch ridge regression with standardized columns, zero start, grid spacing .25, and objective $L(x)=\|Zx-y\|^2/(2n)+.025\|x\|^2$. Write M for its positive definite curvature and a for its minimizer. At each update read $Q_i(x,U)=g_i\lceil x_i/g_i-U_i\rceil$ and write $e=Q-x$. Use an independent uniform vector at each block start and keep it through all R updates. With $A=I-\eta M$,

$$
m_{k+1}=a+A(m_k-a),\qquad
D_{k+1}=a+A(D_k-a)-\eta M e(z_k,U_{\lfloor k/R\rfloor}).
$$

X evaluates the residual at $z_k=X_k$. Y evaluates it at $z_k=m_k$ along its own deterministic Euler reference, retaining the full drift of Y. The shared input makes the following three questions distinguishable.

1. With the **same randomness**, how large is the RMS of $X_T-Y_T$?
2. Across **all possible pairings**, how small can RMS be? That infimum is joint Wasserstein distance W₂. A coordinate or a linear contrast can have its own answer.
3. What does the signed average **loss after a fresh read** capture? We integrate the terminal read independently for each state. For $p_i=\{x_i/g_i\}$ the conditional expectation is $\bar L(x)=L(x)+\frac12\sum_i M_{ii}g_i^2p_i(1-p_i)$. It has a kink at every grid plane.

Let $h=R\eta$, $T=NR$. Write $\Xi$ for the X minus Y expected loss gap, $\Delta_D$ for the reuse cost in D relative to redrawing every microstep at the **same** $\eta$, and $\Gamma=\Delta_X-\Delta_Y=\Xi_{R,\eta}-\Xi_{1,\eta}$. At R=1 the last quantity is identically zero even with a nonzero gap. A fresh large step h changes the Euler reference too. It is useful for a separate same-draw control.

## 3. What the existing regression experiments showed

Both studies below predate the theoretical submission. The comparison with the synchronous coefficient on saved Yacht endpoints came afterwards. Neither dataset is a fresh test.

**Yacht.** Starting from the public data and the stored endpoints, reconstruction of 524,288 conditional risks agreed to $6.4\times10^{-16}$ in absolute error. All 54 interval checks for arm levels, within-scheme gaps and reuse contrasts matched the old large-sample paired intervals (95% Bonferroni over 72 contrasts, plus $10^{-9}$). There were 32,768 streams. The shorter run is a prefix of the longer one. The microstep is 1/512 throughout. Changing T here changes the duration.

| T | R | RMS × 1,000 | Forecast error | Ξ × 1,000 | ΔX × 1,000 | ΔY × 1,000 | Γ × 1,000 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1024 | 1 | 1.372 | +0.32% | +.00069 | 0 | 0 | 0 |
| 1024 | 16 | 10.726 | +2.68% | 1.267 | 1.720 | .454 | 1.266 |
| 1024 | 32 | 17.548 | +5.55% | 2.016 | 3.040 | 1.024 | 2.016 |
| 1024 | 64 | 27.563 | +13.02% | 2.921 | 4.999 | 2.079 | 2.920 |
| 4096 | 1 | 1.433 | +0.66% | −.00050 | 0 | 0 | 0 |
| 4096 | 16 | 11.775 | −2.00% | 1.160 | 1.544 | .385 | 1.160 |
| 4096 | 32 | 20.054 | −4.36% | 2.054 | 3.197 | 1.142 | 2.054 |
| 4096 | 64 | 34.208 | −4.59% | 3.443 | 6.139 | 2.696 | 3.443 |

At R=1 the synchronous discrepancy was 28.2% and 32.8% of X's RMS fluctuation about its Euler reference. The gap intervals in millionths of loss were [−2.66, 4.03] and [−3.18, 2.18]. This contrast explains why inspecting just average loss could miss substantial paired motion. At the longer duration the coefficient prediction was already slightly above the eight-cell RMS interval. At R=64 even its bias direction depended on duration. [All arm levels and intervals](results/yacht.csv)

The old finite-step candidate P added a Gaussian drift and variance response to an exogenous prediction E. The strong controls S and S0 simplified drift, retaining or dropping the variance response. For R=64 the candidate forecast Γ of .005142 and .004655 versus .002920 and .003443. The .001 tolerance failed in both windows. Average absolute-error improvements on Γ over S and S0 were only .000021 and .000115 against the .0005 hurdle. The same hurdle failed for ΔX. The original negative result stands. Γ accounted for 56–75% of ΔX by point estimates across reused cells, while ΔX was only .78–3.12% of the fresh X level. This ratio is historical arithmetic outside the special four-dimensional theorem. [Rescoring](results/yacht_scores.csv)

**Airfoil.** We regenerated full-curvature training on the original 65,536 source groups from the public data, including the 1,202/301 training/held-out split. The signed quantity below is fixed-threshold X minus per-step fresh X. At time T the native read uses the threshold scheduled for the next update, so a never-refreshed chain retains its training threshold. Independent export integrates a fresh read of each terminal state.

| T | Evaluation | Native difference ± radius | Independent export ± radius |
|---:|---|---:|---:|
| 1024 | Training | −.024300 ± .000390 | +.019669 ± .000270 |
| 1024 | Held out | −.026107 ± .000421 | +.018939 ± .000262 |
| 4160 | Training | −.003554 ± .000366 | +.024908 ± .000275 |
| 4160 | Held out | −.002831 ± .000434 | +.029158 ± .000319 |

The sign flips without changing either trained endpoint. This **auxiliary** comparison uses the old 1,024-comparison adjustment. Holding a threshold for the whole run leaves the draw interval comparable to the horizon. It supplies no small-h sequence.

The original primary family comprised independent export on the training objective, three intermediate periods (64, 256, 512) at two times. All six differences were positive above .001 even at their simultaneous lower limits. The old predictor's worst absolute-error upper bound was .000213, within its .001 target. The historical primary decision also included frozen baseline comparisons. We reproduced the observations and point-forecast errors, leaving the old predictor implementations and their full certification outside this replay. Held-out differences kept the direction, yet three of six prediction errors exceeded .001 even at the lower error limit. At T=4160, periods 256 and 512 leave a 64-step partial block. These correlated windows and a row split cannot establish generalization to new experiments. [All periods and checks](results/airfoil.csv)

## 4. A prospective coefficient test on one new objective

A noise source is a coordinate whose continuous reference does not stay at a grid point. Every initial velocity is nonzero in these [three regressions](frozen/geometry.csv). Source noise thus spans the whole parameter space. The fixed-model theorem predicts a positive synchronous coefficient, and zero coefficients for joint W₂, each coordinate W₂ and the signed loss gap at the same order. It does not predict a finite-h risk sign.

Why three quarters? At two nearby fixed inputs distance z apart, common-threshold residual differences have variance $g z-z^2$. When the input displacement is of size $\sqrt h$, summing the propagated innovation variances over $O(1/h)$ steps gives squared error of order $h^{3/2}$. More precisely let $K(t)=\exp(-tM)M$ and let S be the covariance from convolving the deterministic-path input variances with K on both sides. For duration $\tau$ the theorem and the section 4 second moment give

$$
F(h)=h^{3/4}\left[\int_0^\tau\sum_j\|K(\tau-s)e_j\|^2 g_j\sqrt{2S_{jj}(s)/\pi}\,ds\right]^{1/2}.
$$

The factor outside the brackets is the only mesh dependence. At duration 2 the [locked coefficients](frozen/coefficients.csv) are .148180 on Yacht and **.262114** on the new diabetes objective. The ODE and spectral calculations differed by less than two parts in ten million on these problems. The analytic prediction used no endpoints.

The [design](PROTOCOL.md) was committed before opening diabetes, then the [numerical predictions](frozen/predictions.csv) before simulation. Each level uses 16,384 source groups at $h=2/N$. The table shows the primary fresh-step arm. Bias means forecast / observed RMS minus one. RMS intervals transform the mean squared distance interval, simultaneously across five levels per problem. Risk intervals are pointwise paired 95%, in millionths of standardized loss.

| Diabetes N | Forecast RMS | Observed RMS | Bias and simultaneous interval (%) | RMS / X fluctuation | Ξ × 10⁶ |
|---:|---:|---:|---:|---:|---:|
| 32 | .032764 | .033234 | −1.41 [−2.15, −.66] | 57.6% | −190.74 [−253.78, −127.69] |
| 128 | .011584 | .011503 | +.70 [−.05, 1.47] | 40.9% | −58.91 [−73.09, −44.73] |
| 512 | .004096 | .004057 | +.96 [.21, 1.72] | 29.1% | +.20 [−3.94, 4.33] |
| 2048 | .001448 | .001439 | +.60 [−.16, 1.37] | 20.6% | +.86 [−.57, 2.30] |
| 8192 | .000512 | .000511 | +.14 [−.62, .91] | 14.7% | −.10 [−.61, .41] |

**The predeclared accuracy test passed.** Both finest intervals fall wholly inside ±5%. The coarse and 512-step intervals also resolve small biases away from zero. The coarsest Yacht bias was −6.22% [−6.89%, −5.53%], outside the same band. Useful accuracy on the new objective leaves no universal 5% guarantee.

![Predictions, paired RMS, and signed risk on two fixed regressions](figures/scales.png)

The simple forecasts start at the same theoretical value at N=32. One level finer the square-root forecast is already 1.414 times the three-quarter forecast, and the linear forecast is .707 times it. Across the four finer diabetes levels their mean absolute relative errors were **157.35%, 0.60%, 54.43%** in exponent order .5, .75, 1. Lower bounds on improvement over the alternatives were 155.16 and 52.71 percentage points, above the five-point rule. Giving every exponent the *measured* coarse anchor gave 161.04%, 2.04%, 53.78%. Conservative improvement bounds were still 156.61 and 49.47 points. This distinguishes the anchored predictions without estimating a slope. [Per-cell comparisons](results/baselines.csv)

**What is held fixed matters.** Each block contains four updates of size $h/4$. Its first draw drives the large step h, while the fine arm refreshes every $h/4$. On diabetes the block versus large X endpoint RMS divided by h went from .330 to .318, and the corresponding Y number from .105 to .090. These are consistent with the order-h block comparison. At N=32 and 128 the block gaps were **+207 and +209** millionths while the fresh large-step gaps were **−191 and −59**. The paired same-h changes were +398 [360, 436] and +268 [262, 275] millionths. This sign change can coexist with agreement in a leading strong coefficient.

At fixed microstep the N=32 reuse costs were +.002830 in X and +.002583 in Y. Their gap Γ was +.000247 [.000196, .000298]. At N=8192 the costs were about 9.96 and 4.88 millionths with Γ about 5.08 millionths. On the .001 development scale the first two costs were material, their difference was small. The gap at common h and the missed reuse cost even have different magnitudes. [All three arms](results/mesh.csv)

At the finest diabetes level the ten empirical coordinate W₂ values were about 9–15 millionths, compared with 141–175 millionths of coordinate synchronous RMS. With equal half samples, paired empirical distances were 12–16 millionths and independent within-law controls about 17–33 millionths. At this resolution, marginal similarity cannot identify the joint law. A held-out direction diagnostic below finds a real block mean shift. [Coordinate tables](results/axes.csv)

## 5. When the joint law sees something each coordinate misses

Take unit grids, $x_0=a=(1/2,0,\ldots)$ and duration one. Use the upper-left 1D and 3D blocks and then the entire [specified matrix](docs/METHODS.md#the-weak-link-calculation) at zero link. Only axis 1 is a source. It sends identical inputs to axes 2 and 3. Every Y endpoint therefore has $Y_2=Y_3$. X reads each axis with its own threshold. The normalized difference $d=(e_2-e_3)/\sqrt2$ costs at least $\|d^T X\|_2$ in **any** joint coupling. In 4D the fourth axis is also absent from Y, and its squared displacement adds to this bound. These directions are known before sampling.

![Two-coordinate histogram, marginals, support bounds, transport controls and risk](figures/geometry.png)

At N=65,536 the estimates below divide each discrepancy by $h^{3/4}$. The projection column is a lower bound estimated from X, the synchronous column an upper bound estimated from the shared pairing, and the limiting column an analytic joint W₂ coefficient. A transport optimizer was used only in one dimension by sorting.

| Construction | Synchronous RMS | Joint support lower bound | Limiting joint W₂ coefficient | Signed loss gap | Limiting risk coefficient |
|---|---:|---:|---:|---:|---:|
| 1D | .3145 | 0 | 0 | 0 exactly | 0 |
| 3D | .3708 | .1375 [.1358, .1391] | .1383 | .00649 [.00481, .00817] | 0 |
| 4D | .3711 | .1419 [.1402, .1436] | .1388 | .02325 [.02302, .02348] | .01378 |

In 1D both endpoints stay in [0,1], where final rounding gives loss 1/8 at either code. The tiny positive recorded differences (below $1.5\times10^{-14}$ scaled) are floating-point cancellation. Even here the two supports are disjoint at these meshes. In units of h/2 about the reference, X is integral and Y is a signed sum of powers of $(N-1)/N$. Multiplication by $N^{N-1}$ leaves only the final term nonzero modulo N for Y. Thus total variation can equal one while the W₂ coefficient vanishes.

In 3D the finest scaled empirical W₂ values for axes 2 and 3 were .0155 and .0153, well below the joint support bound. The half-size paired distances were .0166 and .0170, with independent controls .031–.036. The finite marginal signal is unresolved there. The theorem concerns a vanishing coefficient and allows finite differences. Scaled risk fell from .0288 to .00649 while remaining detectably positive at the last mesh. A finite mean loss test would have given a different answer from the limiting classification.

In 4D the first three axes have depth one and the fourth has depth two. The latter is fixed at zero in Y. Its scaled coordinate W₂ is therefore the RMS of X₄, estimated at .0450 versus its limiting .0356. The independent read adds the kink $|x_4|/2$. A kink in axes 2 or 3 acts on an existing leading fluctuation, which removes its signed leading contribution by conditional centering. At axis 4 the kink acts directly on the feedback error. These stationary constructions illustrate the 1, 3, 4 minima. The moving-reference minima are 1, 4, 5. No enumeration of examples could prove minimality. [Full series](results/geometry.csv)

## 6. A transition law that is quantitatively misleading here

In four dimensions change only the symmetric entries (1,4) and (4,1) to $\varepsilon$. The reference stays on the fourth kink. Each fixed nonzero link fills the source space, but now let $u=|\varepsilon|$ tend to zero with h. The direct input is of order $u\sqrt h$. The feedback scale is $h^{3/4}$. Their ratio is $c=u/h^{1/4}$.

With the Gaussian first-layer response $\Lambda$ to a unit link and conditional second-layer displacement H at cancellation, write $\Psi(c)=E[|c\Lambda+H|-|c\Lambda|]$. The [independent calculation](docs/METHODS.md#the-weak-link-calculation) uses 65,536 Gaussian paths, analytic integration over H and importance sampling for $\Lambda$. For R=2 the leading predictions in units of $h^{3/4}$ are

$$
\Xi:\quad \Psi(c)/2,\qquad
\Gamma:\quad [\Psi(c)-2^{-3/4}\Psi(2^{1/4}c)]/2 .
$$

The half comes from the independently averaged loss. The second term for Γ uses the same link and a different draw interval. No terminal fits enter either calculation.

**Continuous calculation.** Estimated Ψ(0) was .027570 (SE .000039), versus .027481 (SE .000028) from direct conditional integration without importance weighting. At c=1 it was .001444 (SE .0000073). At c=64, $c\Psi(c)$ was .001427 (SE .0000074), roughly .54% above the quadrature limit .00141910 and well inside the 10% diagnostic band. The paired panel shift at 64, multiplied by c, was about .00000067. Increasing the deterministic quadrature from 16,384 to 65,536 panels changed the outer constant by less than $4\times10^{-10}$. Treating the mixing variance as independent of the direct input gives .00214630, **51% too large**. Their zero covariance does not justify independence. [Curve](frozen/curve.csv) · [Checks](frozen/constants.json)

**Discrete comparison.** All 24 legal cells missed the ±20% accuracy band for the block gap, the fresh large-step gap and Γ. All three were too large relative to the predictions. Even the unadjusted lower interval limits were above 1.2 times their targets. At the finest mesh, in units of $h^{3/4}$, the results were

| c | Link | Predicted Ξ | Block Ξ [pointwise 95%] | Predicted Γ | Γ [pointwise 95%] |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | .013785 | .02475 [.02445, .02506] | .005588 | .01187 [.01155, .01218] |
| .125 | .0078125 | .005940 | .01753 [.01724, .01782] | .002875 | .00959 [.00930, .00987] |
| .5 | .03125 | .001484 | .01380 [.01353, .01408] | .000749 | .00847 [.00820, .00874] |
| 1 | .0625 | .000722 | .01304 [.01278, .01331] | .000362 | .00814 [.00788, .00841] |
| 2 | .125 | .000358 | .01294 [.01266, .01321] | .000179 | .00827 [.00800, .00854] |
| 4 | .25 | .000179 | .01283 [.01256, .01309] | .000089 | .00826 [.00800, .00853] |

![Finite gaps, isolated fourth kink and continuous tail diagnostic](figures/transition.png)

At exact cancellation the block gap dropped from .04347 to .02475 across the five meshes. The isolated fourth component at the finest level was .01645. Its ±20% classification was unresolved after accounting for uncertainty. The other components still contributed .00830. At c=1 the block fourth component was .00475 and the remainder .00829. Even the fresh large-step fourth component alone, .00382, exceeded .000722. This motivated the separate intervention below. The [full table](results/family.csv) retains adjusted and raw estimates and all the negative results. The predictable control reduced the fresh-gap interval widths by factors of about 2 to 42, with less improvement for Γ.

At cancellation the predicted common reuse term in units of $\sqrt h$ was .01367. At the finest mesh ΔX was .01446 [.01396, .01496] and ΔY was .01382 [.01332, .01432]. Some apparent agreement in total reuse costs can coexist with serious error on their difference. At c=4 both scaled costs exceeded .020, and the link was the largest allowed value. We make no inference about the limiting fraction missed from these cells.

The cap $|\varepsilon|\le1/4$ restricts c to at most 1, 1.414, 2, 2.828 and 4 at these levels. Even c=4 with a weak link of .01 would require 25.6 billion fresh blocks per path at duration 1. The discrete data do not resolve the outer regime $u\to0$, $c\to\infty$. The continuous tail check does not repair the finite-step failure. No contradiction to an asymptotic equivalent follows from the observed errors.

## 7. What changed the interpretation after sealing?

These results were obtained after the main tables were committed. They share the same sources and are exploratory. [Full decomposition, controls and limits](docs/EXPLORATION.md)

* **The read alone reversed a ranking on an ordinary regression.** For diabetes with 32 blocks of four microsteps, the same X and Y terminal states gave a smooth training loss difference of −256 [−300, −211] millionths. Independent export gave +207 [157, 258]. The paired change was +463 [436, 490]. All axes here are sources. This mechanism needs no exact cancellation or hidden coordinate. The nominal .001 material threshold was still larger than either gap.
* **Crossing frequency alone is misleading.** At the same coarse level with fresh large steps, axis 1 of X left the reference cell more often than Y, yet had a smaller average overshoot cost. At 128 fresh steps almost all of the negative grid correction came from axes 1 and 9. At the finest two levels there were no observed terminal cell exits on diabetes. A block mean shift remained visible in a direction evaluated on disjoint streams.
* **A later rounding event matters in the construction.** At N=65,536 and c=1, computing only the fourth gradient input exactly reduced the scaled fourth kink from .003818 to .000733 [.000728, .000739], near the original .000722 leading prediction. Other terms still contributed to total loss. This modified dynamics check helps locate a finite-step effect. It leaves the original test failed and does not establish an improved asymptotic expansion.

## 8. What the evidence can support

For a numerical revision, the prospective RMS predictions, pre-anchored competitors and same-h comparisons are reproducible evidence for finite-scale accuracy on one new objective. The support projection and independent-read examples illustrate the mathematical distinctions. Present the full transition failures wherever the continuous curve is used. The data do not support selling that curve as a finite-resolution loss predictor. The post hoc interventions warrant follow-up as mechanisms, with their status explicit.

The old policy pilots are motivation only. The UCI comparisons are development evidence, including the successful Airfoil training predictor and its held-out limitation. No practical control policy, model-quality gain, generic loss sign, asymptotic outer verification or suppression of all finite law differences is established. All uncertainty describes random thresholds or continuous quadrature, conditional on fixed problems. The scheduled comparison has **one** new regression dataset.

**Checks and provenance.** [Thirty-one independent first-stream checks](results/audit.csv) using reconstructed draws and a long-double ceiling recursion differed by at most $3.7\times10^{-13}$ across tested endpoints. Exact scalar probability propagation at 256, 1024 and 4096 steps provided an additional check. At 4096 the exact RMS .00061438 fell just above the pointwise Monte Carlo interval [.00060228, .00061331]. This miss is retained. No samples were added. [Methods](docs/METHODS.md) · [Source and rights notes](docs/SOURCES.md) · [Execution and AI record](docs/RECORD.md)
