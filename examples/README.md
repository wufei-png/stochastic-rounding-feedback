# Four ways to test a judgment

Run from the repository root. The first example only needs the Python standard library. For the others run `uv sync --frozen` first.

## Keep the experiment fixed and change the question

~~~bash
python3 examples/four_steps.py --read export
python3 examples/four_steps.py --read state
python3 examples/four_steps.py --blocks 1
python3 examples/four_steps.py --tau 1/2 --link 1/8
~~~

[The enumerator](four_steps.py) starts at the minimizer in [§2.3](../paper/v7/manuscript/sections/model.tex). At a current value $x$ on a unit grid the next code is $\lfloor x\rfloor+1$ for $U<\{x\}$ and $\lfloor x\rfloor$ otherwise. Split the remaining uniform interval at that boundary, take products across axes and **keep the narrowed intervals until the end of the block**. Restarting with full intervals at every update would erase reuse. Each block preserves unit mass. To compute expected losses it suffices to sum against each marginal law. These marginals alone cannot give synchronous RMS.

Default $N=2,\ \tau=1/4,\ \eta=1/16,\ \varepsilon=0$. The B−F gap is −0.001003540 for independent export and +0.000027998 for stored-state loss. The [introduction](../paper/v7/manuscript/sections/introduction.tex) uses both final reads. Table 1 (p. 6) lists the independent read, and the discussion below it gives the stored-state gap. With independent export, the B−L gap is +0.000210974. Compare [the separate original implementation](../validation/short.py) and [exact fractions](../validation/short.txt). For $N=1$ the export B−F gap is positive. Neither example establishes a parity law. The small block counts keep exact enumeration inexpensive.

## Use a real objective and the historical random streams

~~~bash
bash reproduce/run airfoil
~~~

[Airfoil](airfoil.py) downloads the checked zip if needed, builds the CPU kernel, runs all 65,536 historical streams and compares the 16 rows with [the saved table](../results/airfoil.csv). It discards the temporary terminal arrays. At 1,024 updates the training contrast is −0.024300 on the scheduled code and +0.019669 on independent export. The two comparisons use exactly the same states in each arm. Here both arms use X. The second arm redraws each update. The first keeps a single threshold vector throughout. This auxiliary test concerns a read rule and does not estimate the feedback gap.

## Ask before sampling whether a mesh looks coarse

~~~bash
.venv/bin/python examples/mesh.py
.venv/bin/python examples/mesh.py --task red --grid .5 --blocks 128
.venv/bin/python examples/mesh.py --task abalone --blocks 128 --tolerance .02
~~~

[This diagnostic](mesh.py) reads only the objective. It uses a scalar grid width on all coordinates and fresh draws every step. For Abalone at $N=32$ the leading RMS is 0.02878028 and the discrete Y calculation gives 0.03183410. Their −9.59% difference triggers the 5% alert. The later [enclosure](../validation/ENCLOSURE.md) spans approximately [0, 0.060092], too wide for a guarantee. The alert is a disagreement between two approximations. Inspect [the observations](../validation/v2/results/score.csv) separately.

Use `--json path/to/objective.json` for a small symmetric positive definite matrix, minimizer and starting point with the following schema. Choose a step in a numerically reasonable range for the curvature. The matrix calculation uses $O(Nd^3)$ arithmetic and ordinary floating point. A custom run is an exploration.

~~~json
{"M": [[1.0]], "a": [0.5], "x": [0.5]}
~~~

For this scalar example choose `--grid 1 --tau 1 --blocks 65536`. The [scalar check](../validation/enclosure.csv) also includes exact short chains.

## Set a maximum acceptable cost

~~~bash
.venv/bin/python examples/budget.py
.venv/bin/python examples/budget.py --budget .00065
.venv/bin/python examples/budget.py --round 2 --id 22
~~~

[This calculation](budget.py) starts with the paired mean and sample standard deviation in `outcomes.csv` for each arm's change. Use `--replay` after a full run to read new summaries. Round 1 regression IDs are 16–33 and round 2 IDs are 0–26. Choose cells using the [first](../validation/frozen/jobs.csv) and [second](../validation/v2/frozen/jobs.csv) schedules.

In [§12, p. 41](../paper/v7/manuscript/sections/validation.tex), with a 0.001 budget on red wine, Y allows reuse and X rejects it. At 0.00065 the Y interval crosses the threshold, so the result for Y is unresolved. These are post hoc decisions on total extra loss. The predeclared tests classified the **error in the cost** at two tolerances. See [the research guide](../RESEARCH.md#when-would-this-change-a-decision).
