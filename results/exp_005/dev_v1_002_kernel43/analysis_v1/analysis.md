# exp005 development analysis

Exploratory results only. Intervals resample question groups; they do not establish a unique causal mechanism or held-out success.

EXP-005 uses kernel 43 and frozen baseline candidates from kernel 42. Its label/position contrasts are within-run. O versus EXP-004 L+ is an across-kernel descriptive comparison, not same-runtime repeatability or an isolated kernel/method effect. Cross-stage timing is not an isolated method comparison. Energy was not measured.

Recorded platform transition: Linux-7.0.0-42-generic-x86_64-with-glibc2.39 → Linux-7.0.0-43-generic-x86_64-with-glibc2.39.

| Condition | Valid / attempted | Correct / attempted | B / valid | Incoherent / applicable valid |
|---|---:|---:|---:|---:|
| O | 300/300 | 192/300 | 214/300 | 19/300 |
| S | 300/300 | 203/300 | 205/300 | 29/300 |
| C1 | 300/300 | 180/300 | 180/300 | 41/300 |
| C2 | 300/300 | 166/300 | 190/300 | 39/300 |

Factorial contrasts: {"label_A_minus_B": {"n": 300, "groups": 292, "estimate_pp": -31.5, "ci95_pp": [-36.07382550335571, -26.936026936026938], "bootstrap_replicates": 10000, "seed": 6060}, "first_minus_second": {"n": 300, "groups": 292, "estimate_pp": -8.166666666666666, "ci95_pp": [-12.54180602006689, -3.8330149501661177], "bootstrap_replicates": 10000, "seed": 6060}, "target_n": 300, "complete_n": 300, "compromised": false, "excluded": []}

See summary.json for all paired contrasts, strata, excluded IDs, uncertainty intervals and timing. See per_question.csv for canonical answers and validation outcomes.

Raw accuracy treats invalid outputs as unsuccessful. Valid-only diagnostics have explicit missingness limits. Supplementary conservative pipeline scores retain the baseline for invalid/incoherent outputs and are not the consistency gate.

No energy or carbon estimates are made. Timing excludes downtime and is not evidence of energy savings. No significance threshold or favourable-run selection is used.
