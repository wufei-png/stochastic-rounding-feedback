# Additional questions after the main results

The complete 46-job tables were signed in `8b34c5f`. They showed two coarse sign reversals between fresh and block risk gaps on diabetes and a large excess beyond the four-dimensional asymptote, including the isolated fourth kink. The following questions arose from seeing those results. All follow-up estimates are exploratory. No new dataset or independent confirmation is claimed.

1. For each regression, separate local slope, off-diagonal quadratic and grid-crossing contributions around its own discrete reference. Contrast the smooth loss and independent export. Remove the zero-mean linear part only when every step is fresh. Check whether a population joint-law difference is detectable from a mean shift in a direction estimated using disjoint streams.
2. In the stationary four-dimensional family, does a further round of feedback at coordinate 4 account for the excess kink response, even though no such noise enters the limiting H? Replay every legal c at N=4096 and 65536 in the large-step arm with unchanged streams and full matrix. Evaluate the fourth gradient input exactly, retaining all other state-dependent reads. Keep the independent terminal read on all four coordinates. Check exact agreement of the Y arm, and report the paired change in the contrast of mean absolute fourth coordinates with its half factor using the same control construction.

## A real-data ranking reversal at the same endpoints

Use the training objective on the unrounded state as a comparison with the independent terminal export. Only the read changes. On the 32-block diabetes arm (four microsteps per block), the smooth difference X minus Y is −255.7 [−300.2, −211.3] millionths of loss. With the integrated export it is +207.2 [156.6, 257.7]. The paired difference between these two gaps is +462.9 [435.9, 489.9]. This reverses the expected-loss ranking. At 128 blocks the smooth interval [−16.0, 2.3] crosses zero. A stable reversal across meshes would overstate the evidence. These are small numerical differences relative to a level near .30 and the .001 material scale.

This example sits within an ordinary positive definite ridge objective with all ten axes excited. It demonstrates that a finite signed effect can occur without the exact invariant spaces of the four-dimensional example. It does not demonstrate that a real processor, optimizer or random dataset typically behaves this way.

### What contributes to the difference?

Let m be the discrete terminal reference for the current arm, $j_i=\lfloor m_i/g_i\rfloor$, $k_i=\lfloor x_i/g_i\rfloor$ and $H=M-\operatorname{diag}(M_{ii})$. With b the standardized feature-response moment vector, the slope on the reference cell at m is $s=Hm-b+(M_{ii}g_i(j_i+1/2))_i$. Define the extra cost relative to extending the reference cell diagonals linearly as

$$
D_i(x)=M_{ii}g_i(k_i-j_i)[x_i-g_i(k_i+j_i+1)/2].
$$

The interpolant on cell k has slope $M_{ii}g_i(k_i+1/2)$ and intercept $-M_{ii}g_i^2 k_i(k_i+1)/2$. Subtracting the line on cell j gives D, including multiple cell crossings. Thus the following holds path by path and was checked numerically,

$$
\bar L(X)-\bar L(Y)=s^T(X-Y)
+\tfrac12[(X-m)^TH(X-m)-(Y-m)^TH(Y-m)]
+\sum_i [D_i(X)-D_i(Y)] .
$$

All components depend on the reference specified above. They are an accounting identity. Holding one contribution fixed generally does not describe a physical intervention. Means in millionths on diabetes are

| N | Scheme | Linear | Off-diagonal | Extra across grid planes | Sum |
|---:|---|---:|---:|---:|---:|
| 32 | Fresh h | 3.94 | −38.91 | −155.76 | −190.74 |
| 32 | Shared h/4 | 1063.60 | −202.44 | −654.00 | 207.16 |
| 128 | Fresh h | −8.71 | .12 | −50.31 | −58.91 |
| 128 | Shared h/4 | 303.59 | −13.51 | −80.65 | 209.42 |
| 8192 | Fresh h | −.041 | −.058 | 0 | −.099 |
| 8192 | Shared h/4 | 5.10 | −.062 | 0 | 5.04 |

With fresh steps the population linear part is exactly zero by conditional centering. Removing it gives a second unbiased estimate. For example, at N=512 the unadjusted gap .20 [−3.94, 4.33] becomes −1.79 [−3.06, −.53] millionths after centering. At N=8192 it becomes −.058 [−.096, −.021]. These were discovered after inspection, with multiple opportunities to find a small signed effect. The primary intervals stand. Reusing a draw destroys the justification for this subtraction. In the shared arm the linear term is positive and partly offset by the remaining terms. On Yacht the analogous shared N=32 contributions were about +2300, +1 and −942 millionths, again with substantial cancellation.

Distance to a terminal grid plane matters relative to fluctuation size. For the fresh N=128 diabetes arm, axis 1 was .00745 from a plane (X SD .00559), axis 9 was .01130 away (SD .00768). Their extra-cost differences were −31.68 and −16.03 millionths out of −50.31 total. At N=32, axis 1 ended outside the reference cell 28.9% of the time for X and 25.2% for Y. Yet its extra-cost difference was **negative**, −38.62 [−57.37, −19.87] millionths. D weights crossings by their overshoot distance. These are terminal events. The analysis does not count intermediate crossings. Zero observed exits at the finest two diabetes levels is a resolution statement.

### Does anything enter a population law on these regressions?

The fixed-model leading joint coefficient is zero on both. At finite h, take the unit vector along the empirical mean of X−Y in the first half of the source pairs. Estimate the signed mean projection in the other half. Conditional on the first half, any unit projection of the mean difference in absolute value lower bounds W₂ by Jensen's inequality. The second-half estimate has a usual pointwise interval. Selection across rows is exploratory.

All ten block rows have positive lower limits. At diabetes N=32 the signed projection is .004586 [.004414, .004758] with synchronous RMS .02809. At N=8192 it is .0000232 [.0000200, .0000263] with synchronous RMS .000508. Yacht at N=8192 gives .0000457 [.0000431, .0000482]. These results identify a joint-law discrepancy under reuse even when the leading coefficient vanishes. A population mean shift also implies some marginal difference. This is distinct from the 3D example's hidden direction. For both fresh arms the population mean difference is exactly zero, so this witness is blind to any other distributional changes.

[All decompositions and projection checks](../results/exploratory/decomposition.csv) · [All coordinates](../results/exploratory/coordinate.csv) · [Implementation](../src/explore.py)

## Removing one feedback channel

For the fresh h arm replace only the fourth component of Q(X,U) used in the gradient by the exact current fourth state. Keep the other three rounded inputs, the entire curvature, all threshold streams and independent export. This removes the fourth residual, leaving the transmitted perturbations through coordinates 2 and 3. The change can propagate back through the other coordinates. The Y arm was regenerated identically for every stream. A separate spectral and long-precision replay checked the first stream of each condition, including the predictable score. The largest endpoint discrepancy was below $1.1\times10^{-14}$.

The table gives half the difference of mean absolute fourth coordinates divided by $h^{3/4}$ at N=65,536. The final column reports the **full loss gap** in the modified comparison on the same scale, including the other kinks and cross terms. The borrowed theoretical curve was derived for the original dynamics.

| c | Ψ(c)/2 | Original fourth | Fourth with exact input | Paired reduction [95%] | Modified total |
|---:|---:|---:|---:|---:|---:|
| 0 | .013785 | .017292 | .013810 | .003481 [.003312, .003651] | .01876 |
| .125 | .005940 | .009906 | .006010 | .003896 [.003760, .004032] | .01148 |
| .5 | .001484 | .004824 | .001502 | .003323 [.003262, .003384] | .00840 |
| 1 | .000722 | .003818 | .000733 | .003084 [.003044, .003125] | .00630 |
| 2 | .000358 | .003353 | .000366 | .002987 [.002958, .003016] | .00658 |
| 4 | .000179 | .003042 | .000185 | .002857 [.002835, .002879] | .00657 |

At N=4096 the reductions range from .00591 to .00812. At cancellation the scaled reduction almost halves under 16-fold refinement. This is compatible with an order-h correction in unscaled units, but two resolutions cannot identify an expansion. For small h the prediction describes noise transmitted to the fourth coordinate from the other two. The fourth input can itself then round on the next update. That additional channel has a visible cost on these meshes. In standard units, its reduction at c=1 is around $7.5\times10^{-7}$ at N=65,536. The striking ratios involve small denominators.

The apparent agreement of the modified fourth component with the curve is insufficient for a corrected predictor. In particular the other components remain large. Control-free estimates at c=2 and 4 in the finest modified arm have intervals spanning zero. Their precise size depends on the justified variance reduction. No additional streams, tuning, alternative reference or fit were used. [All cells and raw estimates](../results/exploratory/channel.csv) · [Numerical checks](../results/exploratory/check.csv) · [Intervention](../src/channel.cpp)
