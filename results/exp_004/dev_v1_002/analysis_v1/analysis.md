# exp004 development analysis

Exploratory results only. Intervals resample question groups; they do not establish a unique causal mechanism or held-out success.

| Condition | Valid / attempted | Correct / attempted | B / valid | Incoherent / applicable valid |
|---|---:|---:|---:|---:|
| L+ | 300/300 | 186/300 | 218/300 | 23/300 |
| L- | 300/300 | 173/300 | 231/300 | not applicable |
| N+ | 300/300 | 201/300 | 145/300 | not applicable |
| N- | 300/300 | 200/300 | 152/300 | not applicable |

primary_neutral: {"n": 300, "groups": 292, "estimate_pp": -2.3333333333333335, "ci95_pp": [-5.704697986577181, 1.0], "bootstrap_replicates": 10000, "seed": 6060}
Compromised by invalid outputs: False

secondary_legacy: {"n": 300, "groups": 292, "estimate_pp": -4.333333333333333, "ci95_pp": [-9.427609427609427, 0.6734006734006734], "bootstrap_replicates": 10000, "seed": 6060}
Compromised by invalid outputs: False

See summary.json for all paired contrasts, strata, excluded IDs, uncertainty intervals and timing. See per_question.csv for canonical answers and validation outcomes.

Raw accuracy treats invalid outputs as unsuccessful. Valid-only diagnostics have explicit missingness limits. Supplementary conservative pipeline scores retain the baseline for invalid/incoherent outputs and are not the consistency gate.

No energy or carbon estimates are made. Timing excludes downtime and is not evidence of energy savings. No significance threshold or favourable-run selection is used.
