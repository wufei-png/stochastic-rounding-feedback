# Reading the experiment as a prediction problem

## Dynamics and estimands

The memory is a real-valued state, approximated numerically in binary64. On an unbounded grid with spacing $g_i$, the read is $Q_i(x,U)=g_i\lceil x_i/g_i-U_i\rceil$. Equivalently, take the floor and add one iff the fractional part strictly exceeds the threshold. Each block has an independent vector of independent uniform coordinates, reused for its R updates, including after a cell crossing. With $e=Q-x$ and $A_s=I-sM$, all three states start at $x_0$. At update $k=bR+\ell$ with $0\leq\ell<R$,

$$
m_{k+1}=a+A_\eta(m_k-a),\qquad
D_{k+1}=a+A_\eta(D_k-a)-\eta M e(z_k,U_b),
\quad z_k=X_k\ (D=X),\quad z_k=m_k\ (D=Y).
$$

Y retains its own linear drift. Its noise is evaluated at the **pre-update Euler reference**. Rounding that reference and replacing Y by it would remove earlier fluctuations. Reusing the same threshold makes later X inputs depend on the current draw. Conditional centering at every microstep would be unjustified.

For an independently redrawn terminal read and a quadratic with curvature C, write $p_i=\{x_i/g_i\}$, $v_i=g_i^2p_i(1-p_i)$. Conditional independence and zero mean errors give

$$
\bar L(x)=L(x)+\tfrac12\sum_i C_{ii}v_i(x).
$$

The correction exactly cancels diagonal quadratic curvature within each open cell. Crossing a grid hyperplane changes the slope by $J_i=C_{ii}g_i$. This is why a smooth quadratic can detect an absolute displacement. We integrate over the new read for **each** endpoint. The native-code Airfoil comparison is a distinct historical endpoint.

Write $\mathcal R_D(R,\eta)=E\bar L(D_{NR})$. The gap $\Xi_{R,\eta}=\mathcal R_X-\mathcal R_Y$ uses the same scheme on both sides. The reuse cost $\Delta_D=\mathcal R_D(R,\eta)-\mathcal R_D(1,\eta)$ keeps the microstep and update count fixed. The missed part $\Gamma=\Delta_X-\Delta_Y=\Xi_{R,\eta}-\Xi_{1,\eta}$ needs four risks. The auxiliary $\Xi_{1,h}$ uses only N large updates. The block and large paths use the same draws. Their endpoint errors are $O(h)$ in fixed finite moments by the block comparison. Subtracting these two gaps measures an integration effect. It cannot replace the fresh-$\eta$ subtraction.

## What is predicted

Set $T=NR$, $h=R\eta$, $Nh\to\tau>0$ and $h\downarrow0$. The Euler path changes with the scheme. The coefficient uses $m(t)=a+\exp(-tM)(x_0-a)$ and $K(t)=\exp(-tM)M$. For fixed inputs separated by z in one coordinate, the common-draw residual difference has variance $g^2\{z/g\}(1-\{z/g\})$. Near zero this is $g|z|-z^2$. An input deviation of order $\sqrt h$ therefore contributes innovation variance of order $h^2\sqrt h$ per fresh step. Accumulating over order $1/h$ steps gives the $h^{3/4}$ RMS scale.

Use two stochastic convolutions with kernel $-K$ and independent Brownian drivers. The first, $G_0$, has diagonal input variances $v_j(m(s))$. The second, $G_1$, has conditional input variances $g_j|G_{0,j}(s)|$. Put $S=\operatorname{Cov}(G_0)$, $B_1=\operatorname{Cov}(G_1)$. For any fixed matrix A the section 4 isometry gives

$$
E\|AG_1(\tau)\|^2=\int_0^\tau\sum_j\|AK(\tau-s)e_j\|^2
g_j\sqrt{2S_{jj}(s)/\pi}\,ds.
$$

The code solves both covariance equations and checks their traces by independent spectral convolution. No empirical endpoint or observed slope enters. A source is any coordinate whose continuous reference does not stay at one grid point, including a constant between grid points. Join j to i if some power $M^l$, $1\le l\le d$, has nonzero ij entry. Depth counts positive-length edges from a source. A loop gives each source depth one. The space $\mathcal V$ is the sum over sources of their Krylov spaces. It contains $Y_T-m_T$ at every mesh.

For a fixed model the section 3 limits after division by $h^{3/4}$ are

| Quantity | Limit |
|---|---|
| Common-draw RMS | $\sqrt{\operatorname{tr}B_1(\tau)}$ |
| Joint or projected $W_2(LX_T,LY_T)$ | RMS of $\mathcal N_L L G_1(\tau)$, where $\mathcal N_L$ projects onto the orthogonal complement of $L\mathcal V$ |
| Signed risk gap | $\tfrac12\sum_{i:\,d_i=2}J_i E|G_{1,i}(\tau)|$ |

For the first two the theory extends to every fixed finite p with corresponding norms. We test p=2. The absolute moment in the third row generally requires the Gaussian mixture, beyond its unconditional covariance. A zero coefficient means little-o at this scale and gives neither an exact equality nor an error tolerance. Positive training curvature makes the risk coefficient positive exactly when there is a depth-two axis. With moving references the minimum dimensions for the three positive limits are 1, 4, 5. The stationary examples show the unrestricted minima 1, 3, 4.

## Support, uncertainty and empirical distances

For every coupling, Y has zero displacement perpendicular to the affine support space. The population RMS of the perpendicular part of X is a lower bound on joint W₂. The common-draw RMS is an upper bound because it supplies one coupling. We estimate both by paired source moments. The error bars on an estimated bound describe uncertainty in that moment. They are not a joint confidence set for W₂.

Sorted equal-sized samples give exact W₂ between **empirical univariate** measures. We also compare the first half X versus the first half Y to X versus X and Y versus Y on disjoint halves, retaining the same sample size. Independent halves can have higher sampling noise than a correlated pair. They calibrate the scale of scatter without giving a calibrated equality test. No multidimensional empirical transportation fit is used. With no missing subspace the analytic joint lower bound from support alone is zero.

For a positive scalar moment use a large-sample Student interval on the mean squared norm and take nonnegative square roots of its endpoints. For the relative RMS $r=\sqrt{E s/E t}$ with $s=\|X-Y\|^2$, $t=\|X-m\|^2$, use the plug-in influence values $r(s/\bar s-t/\bar t)/2$. All new intervals other than the primary five-level adjustment per dataset are descriptive pointwise 95% intervals. A paired loss difference is one observation per stream. No adjustment creates dataset-level inference.

Anchor the simple power forecasts at the coarse theoretical value, follow the protocol and score every finer level. For the alternative measured anchor let v be coarse RMS over fine RMS. The gain against exponent p is $|v q^{-p}-1|-|v q^{-3/4}-1|$ with $q=N/32$. Evaluate both endpoints and any enclosed breakpoints of the ratio interval. Take averages of the lower bounds. This works without assuming the scores at different levels are independent.

## The weak-link calculation

Use the upper-left blocks in dimensions 1 and 3, and the entire matrix in dimension 4,

$$
M_\varepsilon=\begin{pmatrix}
1&1/4&1/4&\varepsilon\\
1/4&1&0&1/4\\
1/4&0&1&-1/4\\
\varepsilon&1/4&-1/4&1
\end{pmatrix},\quad |\varepsilon|\le 1/4,\quad
x_0=a=(1/2,0,\ldots,0),\quad g_i=1,\ C=M_\varepsilon .
$$

The training reference never moves. At zero link, coordinate 1 alone supplies source noise. Coordinates 2 and 3 receive it equally. Thus the normalized difference $(e_2-e_3)/\sqrt2$ annihilates Y. In four dimensions the same is true of $e_4$. Independent reads of X in coordinates 2 and 3 break this equality. Coordinate 4 then sees their difference at its kink. The 3D individual coordinates all have depth one. In 4D coordinate 4 has depth two only at cancellation. Each fixed nonzero link makes the source space full.

At zero let $k=K_{42}=-K_{43}=K_{21}$ and $\ell=\partial_\varepsilon K^\varepsilon_{41}|_0$. In the sum and difference basis the blocks have eigenvalues $1\pm\sqrt2/4$. The code uses their exponential kernels and divided differences, checked against a matrix Fréchet derivative. For duration 1 let $\Lambda=-\frac12\int_0^1\ell(1-s)\,dW_{0,1}(s)$ and $B=2\int_0^1 k(1-s)^2|G_{0,2}(s)|\,ds$. This scalar B differs from $B_1$ above. Given the first driver, $H=G_{1,4}(1)$ is centered normal with variance B. Define $\Psi(c)=E[|c\Lambda+H|-|c\Lambda|]$.

The direct and feedback variables share the first driver. Generate standard Gaussian midpoint increments, compute the two exponential filters for $G_{0,2}$ and regress the path on $\Lambda$. Its residual is independent of $\Lambda$. For each c, add the conditional mean back at a scalar x drawn from a Student distribution with 3 degrees of freedom and scale $\min(.25,.06/c)$ (.25 at zero). Weight by the normal density of $\Lambda$ divided by this proposal density. For $w=|cx|/\sqrt B$, analytically integrate H to get the excess $\sqrt{2B/\pi}\exp(-w^2/2)-2|cx|\Phi(-w)$. This concentrates computation around the narrowing kink. Share paths across c and aggregate four increments to check time resolution. Use a trapezoid for B, including its zero initial value. At zero also integrate $\sqrt{2B/\pi}$ directly without importance weights.

The conditional density formula gives $K_{\rm out}=f_\Lambda(0)E[B\mid\Lambda=0]$. Compute it by replacing $|G_{0,2}(s)|$ inside B by $\sqrt{2/\pi}$ times its conditional SD. The conditional variance equals the marginal variance minus $\operatorname{Cov}(G_{0,2}(s),\Lambda)^2/\operatorname{Var}(\Lambda)$. Dropping this subtraction gives the independence shortcut. Refinement differences and Monte Carlo standard errors are separate diagnostics.

The joint limit is $u=|\varepsilon|\to0$ together with $h\to0$, $c=u/h^{1/4}$. For $\lambda=1/R$ the targets are

$$
\Xi_{R,\eta}\sim\tfrac12 h^{3/4}\Psi(c),\qquad
\Gamma\sim\tfrac12 h^{3/4}[\Psi(c)-\lambda^{3/4}\Psi(c/\lambda^{1/4})]\quad (R\ge2).
$$

Both reuse costs have leading term $(1-\sqrt\lambda)A_\tau\sqrt h$, where $A_\tau=2\sqrt{S^0_{22}(\tau)/(2\pi)}$. Only when $c\to\infty$ as $u\to0$ do the outer equivalents $hK_{\rm out}/(2u)$ and $(h-\eta)K_{\rm out}/(2u)$ follow. A finite c at a large fixed link cannot establish them.

## Variance reduction and checks

For a fresh chain with step s and L steps, define $W_k=A_s^{L-1-k}M$. Project the centered current state to the terminal time without future noise. For each of axes 2–4 use a predictable sign score at this projection, smoothed by the remaining direct variance $s^2\sum_{l\ge k}W_{l,i1}^2/4$. The score is a tabulated erf, set to zero for vanishing variance. Multiply by the corresponding component of the projected innovation $-s W_k e(z_k,U_k)$ and sum over k. Conditional on the prefix each increment has zero expectation. A lookup approximation affects efficiency only. Subtract half the X minus Y control from the corresponding kink difference. Sum all three controls with the same half factor for the total gap. The block estimator borrows the fresh large-step control, whose expectation is zero even though the trajectories are correlated. The fine chain uses its own control. No martingale assumption is made at the later microsteps of a reused block.

For descriptive ±20% classifications widen the endpoint interval by 1.96 times the continuous estimate's standard error plus the absolute paired panel shift, on the scale of the prediction. This is a sensitivity check, without guaranteed coverage of discretization bias. Four-dimensional raw and adjusted results remain side by side.
