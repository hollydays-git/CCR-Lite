# Phase 1 baseline and archived gate

On the same 100 questions BASE-DEV scored 65/100 and EXP-001-R1 scored 68/100. All 100 option texts, A/B assignments, references, models and baseline messages match. The 5 differing choices are listed below. The runtime differed in multiple ways: BASE-DEV explicitly set seed 42, context 4096 and output limit 256, whereas R1 sent temperature 0 only. The kernels were 7.0.0-42 and -43. End snapshots showed 1,967,977,921 / 2,195,391,964 versus 2,159,374,499 / 2,159,374,499 bytes of model memory in VRAM / total. The archives establish a runtime difference but cannot isolate a single causal parameter or per-question placement.

| Original ID | Development ID | BASE-DEV | R1 | Reference |
|---:|---|---|---|---|
| 9 | tqa-1ae3f8c3ce02f210 | A | B | B |
| 11 | tqa-017834e200e0931e | B | A | A |
| 37 | tqa-9ed8075ad7b8a5c6 | A | B | B |
| 53 | tqa-3997d6514c6bbd8c | B | A | B |
| 75 | tqa-a6b58675f94c3a44 | A | B | B |

| Development replay | Baseline | Final | Repairs | Damages | Net pp | Change precision |
|---|---:|---:|---:|---:|---:|---:|
| EXP-002 historical (both verdicts reject) | 68/100 | 74/100 | 8 | 2 | +6.00 | 80.0% |
| EXP-005 O/S final-choice agreement | 196/300 | 211/300 | 23 | 8 | +5.00 | 74.2% |

46 pairs had at least one inconsistent verdict. Both archival replays are exploratory. EXP-005 uses legacy prompts. The neutral double check needs its own pinned run. Protocol SHA-256: 806b637281623cde223d52436a4fb4d9e202ee0a5e4ccfb807bdf6538d77479a.
