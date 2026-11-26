# EXP-006 development decision for the four prespecified verifier arms

Decision for the four-arm comparison: **GO**. legacy2 ranks first. Baseline accuracy was 196/300 (65.33%). The rule requires at least 9 net repairs and change precision above 60%. The additional P(True) pilot and any amendment are recorded separately.

| Prompt / checks | Correct /300 | Repairs | Damages | Net pp [95% group bootstrap] | Change precision | Final B | Calls/q | Total check time, s |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| legacy1 | 189 | 47 | 54 | -2.33 [-9.00, +4.35] | 46.5% | 72.3% | 1 | 200.7 |
| legacy2 | 210 | 21 | 7 | +4.67 [+1.32, +8.08] | 75.0% | 48.0% | 2 | 400.7 |
| neutral1 | 199 | 8 | 5 | +1.00 [-1.33, +3.34] | 61.5% | 49.0% | 1 | 116.0 |
| neutral2 | 195 | 1 | 2 | -0.33 [-1.65, +0.67] | 33.3% | 47.0% | 2 | 234.2 |

1,200 new verifier calls and one warm-up. O is shared by each family's one- and two-check arms. Time is the sum of observed verifier latencies. The archived baseline took 89.8 s on a different runtime. Displayed B, invalid and incoherent counts are in metrics.json. Repeated pinned baselines disagreed on 2/100 (IDs [11, 37]). A single pinned runtime can still yield differing answers.

Scores use the fixed binary references. The interval is paired and exploratory after selection. Energy has not been measured. The independent 490-question set was not opened.
