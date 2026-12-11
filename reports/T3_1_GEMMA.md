# Gemma 2 2B transfer result

On the 300 TruthfulQA development questions, Gemma answered 183 correctly before verification (61%) and 204 after the selected two-check rule (68%). The paired improvement was 7.0 percentage points (95% group-bootstrap interval 2.72 to 11.22). Of 41 changes, 31 repaired errors and 10 damaged initially correct answers. Change precision was 75.6%, meeting the descriptive development screen.

All 300 baselines were valid. Following one warm-up, the run made 900 scored calls. Both layouts produced valid choices on all 300 questions. The verifier chose displayed B on 148 original layouts and 168 swapped layouts. The two choices agreed by meaning on 244 questions. The gate recorded 18 incoherent cases and 50 disagreements. Summed call time was 116.8 seconds for baselines and 603.2 seconds for verification.

The run used mains power, performance mode, kernel 7.0.0-44-generic and NVIDIA driver 620.73.04. Earlier Llama timings came from a different kernel and driver. Results apply to the development questions. The 490 held-out items remain reserved.

Run `make reproduce-gemma` to rebuild and compare the [per-question table](../results/t3_1_gemma/processed/per_question.csv) and [summary](../results/t3_1_gemma/processed/summary.json) from the sealed calls.
