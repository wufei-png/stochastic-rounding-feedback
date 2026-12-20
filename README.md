# Which rounding discrepancies survive observation?

Two quadratic learning recursions see the same random thresholds. X evaluates the rounding residual at the current state. Y evaluates it along the deterministic Euler path. How much of their disagreement survives a change of pairing or an independent final read?

**[Research report](REPORT.md)** · [中文讲解与作者自测](docs/CHINESE.md) · [Protocol](PROTOCOL.md) · [Methods](docs/METHODS.md) · [Tables](docs/TABLES.md)

On a new diabetes ridge objective, the predicted shared-draw RMS was within 1% by point estimate at both finest levels. On the controlled four-dimensional family, the leading loss predictions missed the ±20% band in **every** tested cell. A [post hoc intervention](docs/EXPLORATION.md) isolates one reason. The original comparisons remain unchanged.

[Regression scales](figures/scales.png) · [Joint and marginal evidence](figures/geometry.png) · [Weak-link transition](figures/transition.png)

## Reproduce

From the clone root on Linux with uv, Python 3.11, GNU Make, GCC/OpenMP and GNU time. The default build uses x86-64-v3. The first run retrieves the two public UCI archives. No manuscript, private training files, GPU or external compute is required.

```bash
uv sync --frozen
make test verify
make quick
make figures
```

The quick example writes to `runs/quick/` and serves only as a smoke test. Figures rebuild from the signed formal aggregates and frozen predictions. For the complete study including the separate post hoc checks run

```bash
make all-results
```

For the scheduled experiment alone run `make formal && make compare`. The original batch took about nine minutes on four CPU threads. Results go under `runs/`. [Runbook, detached execution and recovery](docs/RUN.md) · [Data, licenses and citations](docs/SOURCES.md) · [Signed history and AI assistance](docs/RECORD.md)

This post-submission numerical study uses historical policy aggregates as motivation and Yacht and Airfoil as development evidence. Only the diabetes objective was new. All inferences concern fixed objectives and rounding randomness. No policy training, clinical prediction or generalization experiment is claimed.
