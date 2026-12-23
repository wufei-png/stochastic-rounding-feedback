# What can an observation tell us about rounding feedback?

[Start here](README.md) · [Evidence by claim](evidence/index.md) · [Runnable examples](examples/README.md) · [48-page author manuscript](paper/v7/Which-Errors-Reveal-State-Feedback-in-Stochastic-Rounding.pdf) · [Figures and tables by page](evidence/index.md#figures-and-tables)

A model of rounding noise can get the scale of a parameter discrepancy right and still send us to the wrong side of a loss budget. To see why, begin with two ways of reading the **same** trained models. Then change the noise model, and keep track of which observation each approximation is supposed to predict.

**Reading paths**

* For a first example, [change the read](#why-look-twice) and then [change the baseline](#which-cost-would-the-approximation-miss).
* For the mathematics, follow [the three coefficients](#what-theory-predicts), [the missing loss](#where-the-missing-loss-went) and [the forecasts](#turning-the-theory-into-forecasts).
* For a practical choice, go to [the held-out tests](#what-survived-external-testing) and [the loss budget](#when-would-this-change-a-decision).

## Why look twice?

**Historical motivation.** In PocketRL two candidates used the original matrix step A and a half step H. The old policy P supplied the prefixes. One diagnostic asked how much closer H was to P than A was. Another compared H directly with A. For the historical budget $B=0.0002$ nat per action these are

$$
S=\frac{D(P\Vert A)-D(P\Vert H)}{B},\qquad
D_{\rm direct}=\frac{D(H\Vert A)}{B}.
$$

Here $D$ averages conditional KL on sampled old prefixes. In the second pilot, evaluating the same stored values in HF BF16 gave $S=-0.01581$ with a position-sampling guard of ±0.11364. A change of ranking is unresolved. Yet direct disagreement was **1.32456 budgets**, compared with 0.00172 in the promoted FP32 evaluation. Both BF16 candidates were above budget relative to P. A small difference between their distances from P tells us little about their mutual distance.

Each pilot used 4,096 sampled positions from 128 responses at update six. The two pilots share questions. The [retained summaries](inputs/pilot.csv) support [this arithmetic](results/precision.csv), including the paired BF16 minus FP32 comparisons. The guards and deletion extrema are inputs. There is no logit-level replay, intervention on the randomization mechanism or estimate of freely generated sequence quality. BF16 execution alone supplies no evidence that the following uniform-threshold model generated these effects. [More on the earlier measurements](REPORT.md#1-an-observation-that-motivated-the-question)

**A change of ranking on Airfoil.** Train with one vector of rounding thresholds held for the entire run, or redraw it at every step. In each arm retain the terminal state and the code that the next update would read. Subtract redraw-every-step loss from fixed-threshold loss. A negative number favors holding the thresholds.

| 1,024 updates, 65,536 streams | Next scheduled code | Independent final rounding |
|---|---:|---:|
| Training objective | −0.024300 ± 0.000390 | +0.019669 ± 0.000270 |
| Held-out rows | −0.026107 ± 0.000421 | +0.018939 ± 0.000262 |

The scheduled code in the fixed arm retains the training threshold. It depends on the history that produced the terminal state. An independent read removes that dependence. The same reversal between reads occurs at 4,160 updates. Run `bash reproduce/run airfoil` for the [complete replay](examples/airfoil.py). These auxiliary intervals use the original 1,024-comparison adjustment. Both arms use state feedback. Holding a draw to the end also keeps the refresh interval comparable with the horizon, outside the small-interval limit below.

The historical primary forecast concerned **independent export on training data** for periods 64, 256 and 512 at both times. Its worst absolute-error upper bound was 0.000213, within 0.001. Three of the six errors on the held-out objective exceeded 0.001 even at the lower limit. That predictor used a training-based proxy for the held-out loss. A prediction can be quite specific to an evaluation rule. [All rows](results/airfoil.csv) · [Forecast reconstruction and baselines](history/README.md)

## What exactly changes in training?

**Model.** Store the state exactly. Read it on an unbounded coordinate grid of widths $g_i$ to take a full-batch quadratic gradient step. Let $M$ be symmetric positive definite, $a$ the minimizer, $Q_i(x,U)=g_i\lceil x_i/g_i-U_i\rceil$ and $e=Q-x$. Draw independent uniforms across coordinates and blocks. Hold $U_b$ through the $R$ microsteps of block $b$. Starting from the same $x_0$, write $A_s=I-sM$ and use

$$
\begin{aligned}
m_{k+1}&=a+A_\eta(m_k-a),\\
X_{k+1}&=a+A_\eta(X_k-a)-\eta M e(X_k,U_b),\\
Y_{k+1}&=a+A_\eta(Y_k-a)-\eta M e(m_k,U_b).
\end{aligned}
$$

X reads the current state. Y evaluates only the residual along the **pre-update** Euler reference $m_k$. Its own drift remains. The residual at a fixed input is centered. After earlier steps with the same threshold, the input to X may already depend on it. Conditioning at block starts matters.

Three questions call for different calculations.

| Question | Observation | What can be missed? |
|---|---|---|
| Can Y track X with the very same draws? | Synchronous RMS $\sqrt{\mathbb E\lVert X_T-Y_T\rVert^2}$ | A large paired difference may be removable by pairing endpoints differently. |
| Does the observed population law change? | $W_p(LX_T,LY_T)$, the smallest $L^p$ distance over all couplings **after** applying a chosen linear observation $L$ | Coordinate histograms discard joint directions. |
| Does exporting the model expose an error? | Signed risk gap $\Xi=\mathbb E[\bar L(X_T)-\bar L(Y_T)]$ | Opposite effects can cancel. The answer depends on the evaluation curvature and final read. |

For a quadratic evaluation with Hessian $C$ and an independent final read, put $p_i=\{x_i/g_i\}$ and $v_i(x)=g_i^2p_i(1-p_i)$. Then

$$
\bar L(x)=L_{\rm ev}(x)+\tfrac12\sum_i C_{ii}v_i(x).
$$

The formula integrates the final draw exactly. The diagonal quadratic cancels locally and the slope jumps by $C_{ii}g_i$ at a grid plane. This is the kink that will expose some errors. Applying this formula to a code read with a retained training threshold would change the estimand. [Model and proof](paper/v7/manuscript/sections/model.tex) · [Loss code](src/common.py)

## Which cost would the approximation miss?

Hold the duration $Nh$ fixed across three schemes, with $h=R\eta$. Each scheme uses its own discrete Euler reference.

| Scheme | Updates | Independent draws | Risk gap X minus Y |
|---|---|---|---|
| B, labelled P in validation files | $NR$ of size $\eta$ | $N$, each reused $R$ times | $\xi_B$ |
| L, large steps | $N$ of size $h$ | $N$ | $\xi_L$ |
| F, fresh microsteps | $NR$ of size $\eta$ | $NR$ | $\xi_F$ |

Write $\Delta_X$ for X's expected loss in B minus its expected loss in F. Define $\Delta_Y$ the same way. Positive $\Gamma$ means Y understates the signed cost. The identity

$$
\Gamma=\Delta_X-\Delta_Y=\xi_B-\xi_F
=(\xi_B-\xi_L)+(\xi_L-\xi_F)
$$

requires both subtractions. At $R=1$, $\Gamma=0$ even if $\xi_F\ne0$. B−L keeps the refresh interval fixed while changing the integration step and read locations.

**An exact counterexample.** Run `python3 examples/four_steps.py`. Under independent export, B−L gives +0.000211, L−F gives −0.001215 and their sum is **−0.001004**. Reuse increases loss by 0.003663 in X and by 0.004666 in Y relative to F. Relative to L both losses fall, by more in Y. A positive first term can therefore lead to the wrong sign for the question at fixed $\eta$. With the same trajectories, the [stored-state comparison](examples/README.md) in the introduction gives **+0.000028** for B−F. The cost is positive in both models under both reads. The prediction error changes sign. It uses interval intersections and rational arithmetic. [Table 1](paper/v7/manuscript/sections/model.tex) · [Exact fractions](validation/short.txt)

**Historical evidence on Yacht.** At $\eta=1/512$, $T=1024$ and $R=1$, the loss gap was 0.69 millionths with interval [−2.66, 4.03]. Paired RMS was 28.2% of the RMS fluctuation of X about its reference. The mean loss alone could conceal a substantial paired discrepancy even with fresh draws. At $R=64$ the old predictor of $\Gamma$ gave 0.005142 against 0.002920. At $T=4096$ it gave 0.004655 against 0.003443. Both missed the 0.001 tolerance. The exogenous cost $\Delta_Y$ itself was predicted well. The error was concentrated in the feedback correction. Even before the runs, the [distance between the candidate forecasts](history/README.md#yacht-separates-x-and-y) ruled out the required improvement over the scalar rivals. A later coefficient check used these same endpoints. [Levels and differences](results/yacht.csv) · [Historical scores](evidence/legacy.txt)

## What theory predicts

**Proved for fixed parameters.** Let $h\downarrow0$ and $Nh\to\tau>0$. The positive integer $R$ may vary. The continuous reference is $m(t)=a+\exp(-tM)(x_0-a)$. Call a coordinate a source unless it stays at one grid point throughout. A constant between grid points is a source. Put $K(t)=\exp(-tM)M$.

At two fixed inputs separated by $z$ in one coordinate, common-threshold residuals differ with variance $r(g-r)$, $r=z\bmod g$. Near zero that is $g|z|-z^2$. The displacement of X from the reference is typically of order $\sqrt h$. Squared step weights of order $h^2$, a variance of order $\sqrt h$ and order $1/h$ draws suggest mean square $h^{3/2}$. The [joint limit](paper/v7/manuscript/sections/process.tex) justifies the resulting RMS scale $h^{3/4}$. It gives a first Gaussian fluctuation $G_0$ with covariance $S(t)$ and a second fluctuation $G_1$ that is centered Gaussian **conditional on the first noise path**.

For fresh-step RMS the leading prediction is

$$
h^{3/4}\left[\int_0^\tau\sum_j \|K(\tau-s)\mathbf e_j\|^2
g_j\sqrt{2S_{jj}(s)/\pi}\,ds\right]^{1/2}.
$$

The [fixed-model theorem](paper/v7/manuscript/sections/fixed.tex) gives this same leading scale under block reuse. For other observations one needs the geometry of the first fluctuation. Let $\mathcal V$ span the propagated source vectors $K(t)\mathbf e_j$. Join $j$ to $i$ when $K_{ij}$ is not identically zero. One edge includes all linear propagation from one noise input. Depth is the shortest **positive** path length from a source, so sources themselves have depth one.

* Synchronous error has a positive coefficient whenever there is a source.
* For any fixed linear observation and finite $1\le p<\infty$, the $W_p$ coefficient is the $L^p$ norm of the component of $LG_1(\tau)$ orthogonal to $L\mathcal V$. Projecting before observing can give the wrong subspace. A coupling can remove the in-space motion at this order.
* The risk coefficient is $c_1=\tfrac12\sum_{d_i=2} C_{ii}g_i\,\mathbb E|G_{1,i}(\tau)|$. With strictly positive diagonal entries it is positive exactly when a depth-two coordinate exists. Conditional centering removes the leading signed effect at a kink already crossed by the first fluctuation. A zero coefficient gives $o(h^{3/4})$ and leaves finite error possible.

**A way to see the distinction.** At the minimizer $(1/2,0,\ldots)$ with unit grids, use the nested submatrices of [the four-dimensional example](paper/v7/manuscript/sections/model.tex) at zero direct link. The minimum dimensions for a nonzero coefficient in synchronous error, joint transport and independently rounded training risk are 1, 3 and 4. In one dimension both terminal codes yield loss $1/8$ on the indicated meshes. In three dimensions $Y_2=Y_3$ identically. Thus any joint coupling costs at least the RMS of $(X_2-X_3)/\sqrt2$. In four dimensions $Y_4=0$ and a new term $|X_4|/2$ survives.

[Figure 1 on p. 16](paper/v7/manuscript/figures/geometry.pdf) compares the three observations across five meshes and illustrates two missing directions. The original research plot below adds the marginal comparisons.

![Original research plot of joint and marginal observations](figures/geometry.png)

At $N=65,536$, in units of $h^{3/4}$, the three-dimensional joint support lower bound was 0.1375 while the two marginal empirical $W_2$ values were 0.0155 and 0.0153. Half-sample controls were comparable to or larger than those marginal distances. The bound exploits support. No multidimensional optimal transport problem was solved. [Derivation](paper/v7/manuscript/sections/observations.tex) · [Projection bounds](results/geometry.csv) · [Marginal controls](results/axes.csv)

## Two tests that led in different directions

**The submitted sixth manuscript** proves fixed-model results and a joint weak-link limit. **The subsequent numerical study** fixed a [protocol](PROTOCOL.md) at `aa089ae`, numerical forecasts at `ddf2a03` and outcomes at `8b34c5f`. The two tests below concern different targets.

**A prospective RMS forecast.** On a new diabetes ridge objective, all ten coordinates move off the grid. At duration 2 the continuous coefficient was 0.262114. On the two finest fresh meshes, $N=2048,8192$, relative biases were +0.60% and +0.14%. Both five-level simultaneous intervals passed ±5%. On the four finer levels, exponents $1/2,3/4,1$ with a common theoretical coarse anchor gave mean absolute relative errors 157.35%, 0.60% and 54.43%. The advantage persisted with a measured coarse anchor. The coarse Yacht bias of −6.22% failed the band. [Mesh results](results/mesh.csv) · [Anchored baselines](results/baselines.csv) · [Plot](figures/scales.png)

**A failed loss forecast.** Restore a direct link of magnitude $u=|\varepsilon|$ from axis 1 to axis 4. Direct fluctuations $u\sqrt h$ compete with indirect ones $h^{3/4}$, making $c=u/h^{1/4}$ the relevant ratio. The fourth kink sees the continuous increment $\Psi(c)=\mathbb E(|c\Lambda+H|-|c\Lambda|)$, where $\Lambda$ is the direct fluctuation per unit link and $H$ is the indirect one. For $u\to0$ jointly with $h\to0$ and $\lambda=\eta/h=1/R$, [Theorem 8.1](paper/v7/manuscript/sections/family.tex) gives

$$
\Xi_{R,\eta}\sim\tfrac12h^{3/4}\Psi(c),\qquad
\Gamma\sim\tfrac12 h^{3/4}
[\Psi(c)-\lambda^{3/4}\Psi(c/\lambda^{1/4})]
$$

with $R\ge2$ eventually for the second equivalence. At cancellation the second arm supplies the factor $1-R^{-3/4}$. In the outer regime $c\to\infty$, $u\to0$, the leading $\Gamma$ is $(h-\eta)K_{\rm out}/(2u)$. The sign in the four-step example can therefore differ from the eventual one. Taking $h$ to zero at fixed nonzero link and **then** sending the link to zero matches the constant. The joint limit requires [a separate discrete-chain argument](paper/v7/manuscript/sections/outer.tex).

The continuous constant $K_{\rm out}=f_\Lambda(0)\mathbb E[\operatorname{Var}(H\mid W_0)\mid\Lambda=0]$ was about 0.00141910. Dropping the conditioning gives 0.00214630, 51% too high. The continuous absolute-value constant is $2\Theta(0)$ in [Gordy and Juneja's notation](paper/v7/manuscript/sections/family.tex), with the risk factor one half. This attribution concerns the continuous nested calculation. The discrete terminal laws have atoms.

All **24** admissible cells, up to $N=65,536$ and $c=4$, exceeded 120% of the respective predictions for $\xi_L,\xi_B$ and $\Gamma$ even at the lower pointwise 95% interval endpoints. The continuous [tail calculation](frozen/curve.csv) extends to 64. These discrete meshes never reached that regime. An asymptotic equivalent gave poor finite-step advice. [Full failures](results/family.csv) · [Figure 2, p. 31](paper/v7/manuscript/figures/weak-link.pdf) · [Original transition plot](figures/transition.png)

## Where the missing loss went

At cancellation, duration 1 and $N=65,536$, change units now to **loss divided by $h$**. The fresh large-step prediction was 0.22056 and the estimate was 0.37202 [0.36836, 0.37568]. The discrepancy was large enough to decompose. In the same units $\xi_B/h=0.39604$ and $\xi_F/h=0.20615$. Their difference 0.18989 includes 0.02402 from B−L and 0.16587 from L−F. Dropping the latter loses most of the signal. [Independent reconstruction](validation/audit.txt)

**First mechanism, regular kinks.** Write $D_i=(\mathbb E|X_i|-\mathbb E|Y_i|)/2$ in the unit-grid construction. Locally the loss gap is $D_2+D_3+D_4$ plus the off-diagonal quadratic difference. The [accounting](finite/frozen/history.csv) retains the out-of-cell correction too. Here $D_{23}/h=(D_2+D_3)/h=0.09535$, about 63% of the shortfall. On those two axes the leading signed term vanishes because both chains already fluctuate across the kink. The next term depends especially on paths whose terminal projection is near zero.

For this symmetric pair let $V(s)=\operatorname{Var}G_{0,2}(s)$ and $c(s)=\operatorname{Cov}(G_{0,2}(s),G_{0,2}(\tau))$. With fresh steps at exact cancellation, the [component calculation](finite/THEORY.md) gives $D_{23}=hB_{23}+o(h)$ where

$$
B_{23}=\frac1\pi\int_0^\tau K_{22}(\tau-s)^2
\sqrt{\frac{V(s)-c(s)^2/V(\tau)}{V(\tau)}}\,ds.
$$

The subtraction is the reduction in variance when conditioning on the terminal kink. In the proof, replacing increments backwards gives the density weight at that kink. Controlling the **difference** of conditional third moments allows a signed comparison even though the finite laws have atoms. Dropping the subtraction yields a tempting simpler coefficient $U$. The predicted ratio $B_{23}/U$ changes from 0.645 at duration 1/4 to 0.800 at duration 2. One multiplier learned at duration 1 should struggle at both ends.

**Second mechanism, reading a later fluctuation again.** The fourth axis initially receives the mismatch between upper coordinates. Its new state can itself trigger a further code. In a post hoc paired intervention at $c=1$, $N=65,536$, only the fourth **training residual** was set to zero. The drift, coupling matrix, other reads and final independent read were retained. In $h^{3/4}$ units, the fourth contribution fell from 0.003818 to 0.000733 [0.000728, 0.000739], near the leading forecast 0.000722. The modified dynamics also affect other axes. The change in this component is distinct from the total intervention effect. [Switch code](src/channel.cpp) · [Paired changes](results/exploratory/channel.csv)

At cancellation a fourth-axis jump of size $h$ has size $h^{1/4}=0.0625$ in the scaled coordinates at this mesh. The background standard deviations at the two new durations are about 0.025 and 0.036. Replacing a jump that can cross the whole kink by its variance alone is risky. The [finite-jump approximation](finite/src/jump.py) keeps a compensated jump on a Gaussian background. Successive feedback events have no general remainder bound here.

## Does the correction transfer to a new duration?

**Prospective within the same family.** The duration-one measurements informed the hypotheses. At `ce9bf77` the [plan](finite/PLAN.md), predictions, ten configurations and scoring were fixed before 425,984 independent streams. Outcomes were sealed at `c9f16dd`. The main comparison used the fresh large-step $D_{23}/h$ at zero link. The strong rival scaled the previous measurement at the same $m=1/h$ by $U(\tau)/U(1)$. Here $N=\tau m$.

| Duration | $m$ | Conditional prediction | Calibrated rival | Measured with six-cell simultaneous interval |
|---:|---:|---:|---:|---:|
| 1/4 | 4,096 | 0.030106 | 0.037679 | 0.033007 [0.032500, 0.033514] |
| 1/4 | 65,536 | 0.030106 | 0.036291 | 0.030610 [0.030359, 0.030861] |
| 2 | 4,096 | 0.114654 | 0.115656 | 0.119716 [0.118775, 0.120657] |
| 2 | 65,536 | 0.114654 | 0.111394 | 0.116056 [0.115423, 0.116688] |

Both finest cells passed the precision and ±5% requirements. Mean absolute error (MAE) fell from 0.005171 to 0.000953. The improvement lower bound 0.003967 exceeded the required 0.0015. Giving the conditional coefficient the same calibration reduced MAE further to 0.000297. Both finest intervals still sit above the uncalibrated limit. The coarse short run failed, and the coarse long run lacked precision to separate the rivals. At just two fresh steps of $h=1/8$ the exact short-time $D_{23}/h$ is even negative, −0.003418. [All scores](finite/results/score.csv) · [Exact short chains](finite/exploratory/small.csv)

![Duration transfer and total loss](finite/figures/transfer.png)

The auxiliary fourth-kink reuse increment had the predicted sign in all ten cells. At cancellation the two finest ±25% magnitude tests were unresolved, and the corrected block total had MAE 0.01342 versus 0.01055 simply carrying over the large-step forecast across the six cells. **This experiment has B and L only.** It cannot validate the full $\Gamma$. [Total and component results](finite/results/paired.csv) · [Intervention accounting](finite/results/accounting.csv)

**Post hoc diagnosis.** With the fourth training residual disabled and zero link, axis 4 evolves as $O_{4,k+1}=(1-h)O_{4,k}-h(Q_{2,k}-Q_{3,k})/4$. If the upstream codes never differ, the endpoint stays exactly zero. At $\tau=1/4,m=4096$, this happened for 41.77% of streams. Variance rescaling alone gave the wrong sign of the absolute-moment correction. At $\tau=2$ the zero mass almost disappeared, and a count-only Poisson approximation missed in the opposite direction. Within a reused block the second read can cancel part of a first jump. These [transmission](finite/exploratory/transmission.csv) and [count](finite/exploratory/counts.csv) checks explain why both sparsity and repeated feedback matter. They supply no full order-$h$ expansion for the fourth absolute moment.

## Turning the theory into forecasts

The seventh manuscript separates results with proofs from numerical approximations. All previous datasets and durations were development evidence by this point.

**Regular terminal kinks, proved.** With fixed parameters, $Nh=\tau$ and positive direct noise $\sum_j M_{ij}^2v_j(m(\tau))>0$ at every terminal grid coordinate $i$, [Theorem 7.1](paper/v7/manuscript/sections/regular.tex) gives

$$
\xi_L=h\mathcal B+o(h),\quad
\xi_B-\xi_L=(h-\eta)\mathcal D+o(h),\quad
\Gamma=(h-\eta)(\mathcal B+\mathcal D)+o(h).
$$

$\mathcal B$ sums the conditional kink terms. $\mathcal D$ measures the velocity change when a reused threshold is crossed within a block, including the Euler reference correction. [Exact interval partitions](validation/crossing.txt) check five velocity sign cases up to 32 substeps. The theorem covers the fixed nonzero four-dimensional link. At cancellation axis 4 lacks direct noise. Only the same-interval formula extends to the entire loss there, with second-layer signs on that axis.

**When the mesh can mislead, proved in a different family.** Shrink *both* inputs $b$ to a stationary third coordinate while two upstream coordinates move oppositely. Taking the mesh limit first leaves a positive limiting fresh risk coefficient as $b\downarrow0$. Along $b/\sqrt h\to0$ the risk gaps and $\Gamma$ are $O(b\sqrt h)=o(h)$. [Proposition 10.1](paper/v7/manuscript/sections/finite.tex) leaves the transition at $b\asymp\sqrt h$ open. This scale differs from the $h^{1/4}$ competition when an indirect input survives.

**What to compute for fresh RMS.** The exact mean-square recursion propagates the matrix of second moments of $X-Y$ with $A_h$ and adds $h^2M\operatorname{diag}_j(\mathbb E v_j(X_k-m_k))M$. The conditional mean of the innovation difference is zero for fresh draws. Propagate the exact covariance of Y using $v_j(m_k)$ instead. Then approximate the unknown displacement inside $v_j$ by a centered Gaussian with that covariance. This is the **discrete Y** forecast. A rival iterates a Gaussian approximation to the state covariance as well. Compare the continuous coefficient and discrete Y before sampling with `.venv/bin/python examples/mesh.py`. The historical alert used a 5% difference relative to discrete Y.

After both rounds a [deterministic enclosure](validation/ENCLOSURE.md) was derived for this existing prediction. The proof bounds the Gaussian replacement of independent two-point sums and adds the shared-draw discrepancy. The mean-square enclosure has width $O(h^{7/4})$, giving relative RMS error $O(h^{1/4})$ with a source. In all 61 configurations the [computed bounds](validation/enclosure.csv) were too wide for a 5% guarantee. The numerical illustration uses ordinary floating point.

**What to compute for loss.** There is an exact telescoping identity in [§10.6](paper/v7/manuscript/sections/finite.tex). Take the first $k$ blocks from X and the remaining ones from Y. Increasing $k$ by one replaces just one block, after which propagation is linear. The **local** forecast keeps the exact block, approximates the pre-block state and future noise by Gaussians with Y moments, and uses the same starting fluctuation both inside the block and in its propagated background. The **independent** rival breaks that last dependence while matching the marginal inputs. The identity is exact. The Gaussian substitutions have no general error guarantee. [Implementation](validation/src/local.cpp)

## What survived external testing?

**Round 1.** [Design](validation/PLAN.md) → [34 forecasts](validation/frozen/predictions.csv) → [all scores](validation/results/score.csv). Among 16 controlled configurations the advance alert used the ratio of a one-step jump to the leading terminal standard deviation, $\chi_i=\sqrt h M_{ii}g_i/\sqrt{S_{ii}(\tau)}$. Flagging a maximum above 1/2 caught all five misses of the 20% fresh loss band, with six false alarms. Flagging $N<1024$ caught three and gave one false alarm. All 16 leading RMS predictions passed 5%. The local $\Gamma/h$ MAE of 0.00428 beat the independent 0.02375 here. At $b=1/8,N=64$ local got the B−L sign right and the full $\Gamma$ sign wrong.

The six regression objectives all have nonzero initial velocity on every axis. Their terminal references lie inside cells. For these cases Theorem 3.1 gives zero $h^{3/4}$ transport and risk coefficients. In Theorem 7.1 the regular-kink sum is empty, so only the drift remains at order $h$ for $\Gamma$. This gives a concrete baseline for the cost of reuse even when the leading risk prediction vanishes.

On 18 regression configurations from Power Plant, Real Estate and red Wine Quality, local had lower MAE on L and B−L individually than the independent rival. On the actual target $\Gamma$ it **lost**, 56.7 versus 46.8 millionths of standardized loss. A zero forecast gave 468.0, the asymptotic drift 314.4. At the 0.001 tolerance local missed Power Plant cell 19, forecasting 960 against 1,153 [1,094, 1,211] millionths.

**Revision after seeing round 1.** Fitting Gaussian endpoint laws to measured first and second moments left shape residuals on red wine of −1,199, −1,194 and −424 millionths in B, L and F. The first two nearly canceled. The B−L residual difference was below 26 in magnitude in all six coarse cases. This [development analysis](validation/v2/development.csv) suggested a hybrid, propagated Gaussian moments for B−L and local replacement for L−F. The pilot encountered negative covariance eigenvalues. Projection onto the positive semidefinite cone was fixed before the next test and can introduce bias. The revision left the RMS forecast unchanged.

**Round 2.** The [new rule](validation/v2/PLAN.md) and [numerical predictions](validation/v2/frozen/predictions.csv) were fixed before sampling 27 configurations on Abalone, Auto MPG and Energy Efficiency. Every configuration had 65,536 streams. Results are equally weighted across configurations.

| Forecast | $\Gamma$ MAE in millionths | Correct at ±100 among 23 resolved | Correct at ±1,000 among 27 |
|---|---:|---:|---:|
| Zero | 391.2 | 7 | 24 |
| Drift | 823.5 | 17 | 21 |
| Independent | 211.9 | 22 | 27 |
| Local | 77.8 | 23 | 27 |
| Moment | 83.1 | 23 | 27 |
| Hybrid | 102.0 | 22 | 26 |

The hybrid failed its primary requirement to beat **both** independent and local by at least 10% with positive improvement lower bounds. Saving versus local was −24.2 [−82.0, 14.4] millionths. On Energy cell 22 the hybrid predicted −210 against +496 [370, 623]. The motivating shape cancellation failed. Nine configurations required clipping covariance eigenvalues below $-10^{-12}$. Local's gain over independent was 134.1 [113.9, 143.8], but its lower bound became −35.4 under the integration sensitivity check. [Comparisons](validation/v2/results/summary.csv) · [Figure 3, p. 39](paper/v7/manuscript/figures/validation.pdf) · [v1.0.0 Figure 1](evidence/validation-v1.0.0.pdf)

The smaller tolerance left four cases unresolved. Perturbing the local forecasts by three integration standard errors could change five decisions including two resolved cases. Only six of 27 local intervals fell entirely within ±20% of forecast magnitude, one missed and 20 overlapped a boundary. Classification and magnitude answer different questions.

**A more transferable result.** Discrete Y and the iterative closure passed the 5% fresh large-step RMS test in all 45 regression configurations. These correspond to 33 distinct settings because changing $R$ at fixed objective, grid and $N$ leaves L unchanged. The largest absolute point error of discrete Y was 0.751%. The closure did not establish consistent improvement. Both disagreement checks flagged the four coarse Abalone configurations where the continuous prediction missed by roughly 9–10%. [Recompute all four tables](reproduce/tables.py) · [Expected output](evidence/numbers.txt)

The holdouts test forecasts on **new fixed objectives**, with training loss evaluated on the full standardized tables. Uncertainty covers random thresholds conditional on those objectives. Within each group of 16, 18 or 27 configurations the intervals are two-sided large-sample paired $t$ intervals Bonferroni-adjusted separately per target. Costs use paired changes. RMS transforms the mean-square endpoints. Forecast integration errors are assessed separately. These counts give no population success rate.

## When would this change a decision?

~~~bash
.venv/bin/python examples/mesh.py --task red --grid .5 --blocks 128
.venv/bin/python examples/budget.py
~~~

**Post hoc illustration, §12, p. 41.** On red wine, $g=0.5,N=128,R=2$, discrete Y predicted fresh RMS 0.022565 against 0.022627 observed, an error of −0.27%. Suppose reuse costs at most 0.001 extra loss to be acceptable. At the same $\eta=1/128$, [the paired changes](validation/results/outcomes.csv) yield

| Model used to decide | Extra loss | 95% simultaneous interval | Decision |
|---|---:|---:|---|
| Y, deterministic residual points | 0.000644 | [0.000566, 0.000721] | Allow |
| X, actual state feedback | 0.001852 | [0.001768, 0.001936] | Reject |

Both arms predict an increase. The size changes the action. These raw estimates use the [90-mean adjustment](examples/budget.py) over both chains and all 45 configurations. Subtracting the unrounded means gives 0.001209. The original control-adjusted estimate of $\Gamma$ is 0.001200. Its predeclared tolerance applies to $|\Gamma|$. The example's budget applies to $\Delta_D$. This selected case cannot estimate how often decisions change.

For a new problem, first define how the terminal model is read. If the question is paired fidelity under fresh steps, compare the continuous and discrete RMS calculations and check the enclosure. If a joint law matters, look for missing directions in the observed propagation space. If a reuse decision matters, compute both chains' changes against F. Test whether the conditional kink contribution or a single jump competes with the allowed error. At cancellation even $h^{1/4} B_{23}/p_\tau$, where $p_\tau=\mathbb E|G_{1,4}(\tau)|/2$, is about 0.20 and 0.51 at the two finest duration tests. This ratio concerns one component. Other signed terms may offset it.

Near a loss threshold, direct paired measurement with the intended read is the defensible check. The local loss calculation itself uses 32,768 isolated block evaluations per index in each same-interval scheme at $N=32$, plus Gaussian integrations. There is no demonstrated speedup, policy-training gain or general finite-step guarantee. The missing fourth-axis correction and the small-input transition remain open. Further tuning would require new objectives for confirmation.
