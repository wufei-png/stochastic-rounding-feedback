# Data, attribution and reuse

[Evidence index](index.md) · [CPU instructions](../reproduce/README.md) · [Table 3 and the estimand](../paper/v7/manuscript/sections/validation.tex)

## Rebuild the numerical objectives

From the repository root, after installing the [locked environment](../uv.lock), run

~~~bash
bash reproduce/run inputs
sha256sum -c evidence/archives.sha256
~~~

The first command downloads missing UCI archives into `data/raw/`, checks the original bytes and selected data, reads the installed diabetes files and rebuilds both validation schedules and problem definitions in `runs/`. It compares the latter with the frozen files. The [eight zip digests](archives.sha256) are also convenient for an offline transfer. Store each original, unmodified zip under the indicated cache name. A new zip with the same title may differ. The checks stop on a mismatch.

### Public archives

Each linked UCI Machine Learning Repository entry credits the dataset creators and lists [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). The processing below describes our changes. The repository distributes the derived numerical problems and results. Public raw observations are fetched separately. Dimensions give the retained row count and number of predictors.

| UCI entry and creators | DOI · original archive | Cache file | Selection and response |
|---|---|---|---|
| [Airfoil Self-Noise](https://archive.ics.uci.edu/dataset/291/airfoil+self+noise) · T. Brooks, D. Pope and M. Marcolini (1989) | [C5VW2C](https://doi.org/10.24432/C5VW2C) · [zip](https://archive.ics.uci.edu/static/public/291/airfoil+self+noise.zip) | `airfoil.zip` | 1,503 × 5, scaled sound pressure level. Split below. |
| [Yacht Hydrodynamics](https://archive.ics.uci.edu/dataset/243/yacht+hydrodynamics) · J. Gerritsma, R. Onnink and A. Versluis (1981) | [C5XG7R](https://doi.org/10.24432/C5XG7R) · [zip](https://archive.ics.uci.edu/static/public/243/yacht+hydrodynamics.zip) | `yacht.zip` | 308 × 6, residuary resistance per unit weight of displacement. |
| [Combined Cycle Power Plant](https://archive.ics.uci.edu/dataset/294/combined+cycle+power+plant) · P. Tüfekci and H. Kaya (2014) | [C5002N](https://doi.org/10.24432/C5002N) · [zip](https://archive.ics.uci.edu/static/public/294/combined+cycle+power+plant.zip) | `v7-294.zip` | 9,568 × 4, first sheet of `CCPP/Folds5x2_pp.xlsx`, net electrical output. |
| [Real Estate Valuation](https://archive.ics.uci.edu/dataset/477/real+estate+valuation+data+set) · I. Yeh (2018) | [C5J30W](https://doi.org/10.24432/C5J30W) · [zip](https://archive.ics.uci.edu/static/public/477/real+estate+valuation+data+set.zip) | `v7-477.zip` | 414 × 6, verify and remove the sequential ID, price per unit area. |
| [Wine Quality](https://archive.ics.uci.edu/dataset/186/wine+quality) · P. Cortez, A. Cerdeira, F. Almeida, T. Matos and J. Reis (2009) | [C56S3T](https://doi.org/10.24432/C56S3T) · [zip](https://archive.ics.uci.edu/static/public/186/wine+quality.zip) | `v7-186.zip` | 1,599 × 11, `winequality-red.csv` only, quality score. |
| [Abalone](https://archive.ics.uci.edu/dataset/1/abalone) · W. Nash, T. Sellers, S. Talbot, A. Cawthorn and W. Ford (1994) | [C55C7W](https://doi.org/10.24432/C55C7W) · [zip](https://archive.ics.uci.edu/static/public/1/abalone.zip) | `v7b-1.zip` | 4,177 × 7, omit sex, predict rings. |
| [Auto MPG](https://archive.ics.uci.edu/dataset/9/auto+mpg) · R. Quinlan (1993) | [C5859H](https://doi.org/10.24432/C5859H) · [zip](https://archive.ics.uci.edu/static/public/9/auto+mpg.zip) | `v7b-9.zip` | 392 × 7, remove the name and six incomplete rows, move miles per gallon to the response column. |
| [Energy Efficiency](https://archive.ics.uci.edu/dataset/242/energy+efficiency) · A. Tsanas and A. Xifara (2012) | [C51307](https://doi.org/10.24432/C51307) · [zip](https://archive.ics.uci.edu/static/public/242/energy+efficiency.zip) | `v7b-242.zip` | 768 × 8, use the eight design inputs and heating load. Exclude cooling load. |

### Installed data

[Diabetes regression](https://scikit-learn.org/1.8/datasets/toy_dataset.html#diabetes-dataset) uses [`load_diabetes(scaled=False)`](https://scikit-learn.org/1.8/modules/generated/sklearn.datasets.load_diabetes.html) from scikit-learn 1.8.0. We use all 442 rows, ten predictors and the response as one fixed quadratic problem. See [Efron, Hastie, Johnstone and Tibshirani (2004)](https://doi.org/10.1214/009053604000000067) and the [source cited by the distribution](https://www4.stat.ncsu.edu/~boos/var.select/diabetes.html). The [software license](https://github.com/scikit-learn/scikit-learn/blob/1.8.0/COPYING) is BSD 3-Clause. We have established no separate permission to redistribute patient records. None are stored in this repository.

### From observations to a problem

Use population standard deviations, including the response, computed on the training rows. Preserve the feature basis, set the intercept to zero and use $M=Z^\top Z/n+0.05I$, $a=M^{-1}Z^\top y/n$. Only Airfoil uses a row split. NumPy PCG64 with seed 291 shuffles once. Use the first 1,202 rows for training and its scaling parameters for the remaining 301. The latter objective has no ridge. Operating conditions may overlap. The six later holdouts are **new objectives**. They use full-table training loss on the same records with $x_0=0$ and $C=M$. No test-set regression accuracy follows from their rounding intervals.

| Stage | Parser and digest record |
|---|---|
| Earlier tasks and diabetes | [common.py](../src/common.py) · [manifest](../frozen/manifest.json) with archive and member digests and the two packaged gzip files plus the little-endian binary64 diabetes table |
| First validation | [design7.py](../validation/src/design7.py) · [problems.json](../validation/frozen/problems.json) with archive, member and selected little-endian table digests, matrices and starts |
| Second validation | [second.py](../validation/v2/second.py) · [problems.json](../validation/v2/frozen/problems.json) with the same fields |

Synthetic models are defined directly in [the first schedule](../src/design.py), [the duration study](../finite/src/plan.py) and [the first validation design](../validation/PLAN.md). Inputs called `key` or `seed` fix simulation streams. They contain no credentials.

## Scope of the release

* The [PocketRL summaries](../docs/SOURCES.md#development-evidence-and-reuse) are the start of the reproducible calculation. They support aggregate comparisons only. No training, token sampling, record-level deletion or policy evaluation can be reconstructed from them.
* The [historical appendix](../history/README.md) identifies the selected predictor sources and the comparisons recovered from the earlier projects. The archival reduction helper in the original tree has no role in a clone replay.
* The historical protocols and reports are signed snapshots. References in those files to an earlier private companion describe its status at the time. The package name in the locked environment also predates this public release.
* The 48-page [author manuscript](../paper/README.md) uses two unmodified files from the [Applied Probability Trust](https://www.appliedprobability.org/author-information). The build fetches and verifies them from the publisher. Neither the ZIP nor the style files are redistributed here. Third-party articles, patient rows, checkpoints, prompts and training traces are excluded.
* This author manuscript acknowledges helpful discussions and computing resources from the research group at Shanghai Jiao Tong University. The author reports no specific grant and no competing interests. It carries no acceptance, publication or journal supplementary material status. See the [Cambridge sharing policy](https://www.cambridge.org/core/services/open-research-policies/green-open-access-policy-for-journals).
* The dataset terms apply to the corresponding data. No additional licence for the original manuscript, code or research results is granted in this release. [GitHub describes the default terms for public repositories](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository).
