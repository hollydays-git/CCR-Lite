# Five-arm development decision on 26 November 2026

GO. Retain the legacy prompt with two checks under experiments/EXP-006/SELECTION_4_ARMS.md. It ranks first among all five at 210/300 compared with 196/300 for the baseline, with 21 repairs, seven damages and 75% change precision. P(True) ranks second at 204/300 with 43 repairs and 35 damages. It misses both development thresholds. The prespecified paired interval for the difference between P(True) and the legacy gate includes zero. Treat the ranking as a development decision. Freeze the final evaluation protocol separately before accessing the 490 held-out questions.

To reproduce the five-arm comparison from local archives without inference, run from the project root:

```bash
PYTHONPATH=src:analysis .venv/bin/python analysis/compare_exp006_five.py . results/exp_006/ptrue_extension_20261126 /tmp/ccr-five-arm-reproduction
```

The item-level table and machine-readable comparison are in results/exp_006/five_arm_20261126. The English report with figures is reports/Progress_Report_005_EXP006.pdf.
