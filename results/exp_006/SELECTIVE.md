# Uncertainty-trigger comparison

Development-only transfer to the frozen candidates using legacy2. Fresh O disagreed with the frozen answer on 8/300. Both answers had to parse for the disagreement signal. Unavailable margins trigger no check.

First-token O margin available on 300/300; O and S baseline calls took 70.8 s and 57.4 s. Each selective verifier decision replays pinned EXP-006 calls. Estimates omit new end-to-end wall time and energy.

| Signal | Triggered | Policy | Correct | Repairs | Damages | Signal + verifier calls above frozen candidate |
|---|---:|---|---:|---:|---:|---:|
| disagreement | 51 | selective | 200 | 8 | 4 | 702 |
| disagreement | 51 | matched random | 200 | 5 | 1 | 102 |
| margin_le_0 | 0 | selective | 196 | 0 | 0 | 300 |
| margin_le_0 | 0 | matched random | 196 | 0 | 0 | 0 |
| margin_le_0.25 | 1 | selective | 196 | 0 | 0 | 302 |
| margin_le_0.25 | 1 | matched random | 197 | 1 | 0 | 2 |
| margin_le_0.5 | 3 | selective | 196 | 0 | 0 | 306 |
| margin_le_0.5 | 3 | matched random | 198 | 2 | 0 | 6 |
| margin_le_1.0 | 5 | selective | 196 | 0 | 0 | 310 |
| margin_le_1.0 | 5 | matched random | 198 | 2 | 0 | 10 |

Development choice by accuracy, fewer damages, then fewer extra calls: disagreement. Reference labels are used only for scoring and development selection. Extra signals were measured in their own run. A deployable baseline with log probabilities included could have a different cost from this frozen-candidate analysis.
