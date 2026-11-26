# EXP-003 — Identical-request repeatability control

Validated 200 successful calls and 100 identical-input pairs.
Final-answer disagreement: 3/100.
Verdict disagreement: 3/100.
Either disagreement: 4/100.
Inconsistent IDs: 92, 49, 25, 12.

EXP-002 option-swap disagreement: 47/100.
The substantially larger observed swap disagreement supports option-position sensitivity.
Do not subtract disagreement rates to estimate a causal effect.

This is a single within-session control with consecutive requests; caching may matter.
Between-run differences also exist, and no universal determinism claim follows.
Accuracy uses unchanged dataset references. Candidates remain frozen from EXP-001.
No significance, generalization, total pipeline latency or energy claim is made.
