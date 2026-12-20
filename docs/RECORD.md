# Execution and assistance record

This is a private numerical companion prepared after submission. Neither the submitted text nor any of the earlier studies was modified. The original PDF fingerprint and scope are in the [protocol](../PROTOCOL.md).

| Sequence | Evidence status | Git object |
|---|---|---|
| December 2026 policy aggregates and both UCI studies | Historical development evidence preceding submission | Reduced inputs in this repository |
| December 20 coefficient recheck on saved Yacht endpoints | Post-submission exploratory analysis known before this design | Rebuilt from the original states, aggregate comparator in inputs |
| Protocol, simulator, old checks, fixed grid, counts and stream schedules | Signed local commitment before opening the diabetes data | `aa089ae62da72584c5022cd5c055ddbce67671a3` |
| Dataset and implementation hashes, forecasts, controls and scoring | Signed before simulation | `ddf2a03371b415990d6980aa60d0e743a61c7c00` |
| Complete scheduled tables and [aggregate receipt](../results/receipt.json) | Signed before inspecting outcomes for follow-up | `8b34c5f` |
| Selective fourth-input intervention | Post hoc question and implementation committed before that replay | `9744dfd` |

The protocol is a signed local ordering record. Publication of these commits to the private repository occurred together after the experiments. No independent timestamp service, external preregistration or outside endorsement is implied.

## Computation

One local CPU host, AMD Ryzen 5 5600, Linux x86-64, GCC 11.4.0, C++17, x86-64-v3, no fused multiply-add contraction, four OpenMP threads and single-threaded BLAS. Python 3.11.14, uv 0.10.10, NumPy 2.3.5, SciPy 1.16.3, scikit-learn 1.8.0, Matplotlib 3.10.8. The full estimates used the [locked environment](../uv.lock) and [seed table](../frozen/jobs.csv). The two historical streams preserve the older generator semantics. New stream i initializes xoshiro256** by expanding a mixed key plus index as specified in the kernel. Uniforms use the top 52 bits with half-unit offsets. Coupling within a row is deliberate. Repetitions across the two historical times are prefixes.

Before the first lock a separate 1,024-stream Yacht trial and a modified four-dimensional toy timed the kernel. The signed scheduled run used a detached local tmux batch, 46 jobs and 49 successful stages counting tests, prediction and analysis. The whole batch took about nine minutes. All scheduled conditions, planned repetitions and negative findings are retained. No aborted scientific run, seed change, substitution or rescue fit occurred. A second detached batch ran all eleven additional channel conditions with the original streams. Raw arrays, hash receipts and per-process logs are intentionally outside Git. Reproduction makes its own.

## What was done by AI

An OpenAI Codex generative AI assistant in one user-directed session performed the source inspection, reduction of permitted historical summaries, design, implementation, CPU execution, numerical checks, analysis, visualization, writing and packaging. The user specified the scientific questions, authorized inputs and delivery scope, and encouraged explicitly separate exploratory work. The assistant did not train a language model, access raw policy samples, consult other conversations, seek peer review or change the submitted paper. Independent checks here mean alternative numerical implementations, regenerated observations or a new objective as indicated. No claim is made that the manuscript author personally ran these commands, checked the results or signed off on the interpretation. Git signatures authenticate commits under the configured repository identity. They do not certify scientific validity.
