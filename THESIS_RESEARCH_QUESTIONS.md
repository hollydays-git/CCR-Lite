# Thesis Research Questions and Evaluation Boundaries

Date: 15 November 2026. Progress status updated 20 November 2026
Status: proposed scope alignment based on the thesis proposal, corrected literature review and current implementation. This document is not a retrospective preregistration and does not alter the frozen development protocol or establish supervisor approval.

## Source documents

- [Thesis title](../Thesis%20title): title, Research Objectives, Methodology and Expected Results.
- [Literature Review - Corrected.docx](../Literature%20Review%20-%20Corrected.docx): Problem and Motivation; Small Models and Uncertainty; Energy and Efficiency Measurement; Technical Definition of Fresh Context; Research Gap and Proposed Contribution.
- [Current aim and objectives](THESIS_OBJECTIVES.md).

The proposal and literature review jointly motivate context-separated verification, evaluation of correctness against resource costs, and selective activation based on uncertainty. The existing implementation adds a distinct question about accepting proposed corrections based on consistency. These two decisions must not be conflated.

## Main research question

Canonical wording aligned on 20 November 2026 with [THESIS_OBJECTIVES.md — Main Research Question](THESIS_OBJECTIVES.md#main-research-question), the reference location for future updates.

Under what conditions does verification in a separate context improve the accuracy of answers produced by small local language models compared with answering without verification, and can selective verification reduce the additional time and energy costs relative to always-on verification while preserving answer accuracy within a predefined acceptable margin?

For the currently implemented binary-choice benchmark, correctness means agreement with the fixed dataset reference. Conclusions from this benchmark must not be presented as direct evidence about unrestricted short-answer factuality, hallucination rates, reasoning or code generation.

## RQ1 Effectiveness of verification

Does always-on context-separated verification improve answer correctness compared with single-pass generation, and how many initially incorrect answers does it repair versus initially correct answers that it damages?

Basis: the proposal's main question and the literature review's context-separated verification contribution.

Evaluation: compare baseline and always-on verification on the same held-out questions for each selected model. Report correct counts, paired accuracy differences and uncertainty intervals, repairs, damages, invalid outputs, and error-detection precision/recall where a meaningful verdict exists. Define denominators and handling of malformed or inconsistent outputs before final evaluation.

Current evidence: EXP-001 and subsequent development runs are exploratory. EXP-001-R1 completed on 20 November with full request/response logs and model identity: 68/100 baseline correct, 66/100 after verification, 17 repairs and 19 damages. All 100 baseline answers and 99 final answers match the historical run. See [rerun report](results/exp_001_r1/processed/analysis.md). No final held-out result is claimed. Baseline versus fresh-context verification alone does not isolate the effect of context separation from the effect of an additional inference call; a same-context control would be needed for that stronger causal claim.

## RQ2 Sensitivity and correction acceptance

How sensitive are verification decisions to candidate-answer presence, prompt formulation, option labels and option positions, and can a consistency-based acceptance rule reduce harmful answer changes?

Basis: the literature review's concerns about unreliable self-correction, refined by observed development failures. This is an explicit extension of the original proposal, not a question claimed to have been fixed before the historical experiments.

Evaluation: use development data for EXP-004 and EXP-005 and to specify a limited correction-acceptance design. Distinguish semantic disagreement from displayed-letter disagreement. If a consistency rule is retained, freeze it before held-out evaluation and count every verification call it requires.

Current evidence (updated 17 November): EXP-004 and EXP-005 are complete. EXP-005 reports label and position contrasts on 300 development questions; cross-run comparisons carry kernel and model-placement caveats. The earlier offline gate analysis is exploratory and does not establish final performance. Next is a bounded EXP-006 correction-acceptance design.

## RQ3 Selective verification

Can an uncertainty-based decision made before verification reduce the number of verification calls and their computational cost while keeping answer accuracy within a predefined acceptable margin of always-on verification?

Basis: the proposal's adaptive CCR question and the literature review's core adaptive-verification contribution.

Evaluation: choose an implementable uncertainty signal on development data, account for the cost of obtaining that signal, and freeze the trigger threshold and acceptable accuracy-loss margin before final evaluation. Compare baseline, always-on verification and selective verification. Report trigger frequency, accuracy, repairs, damages, total calls, time and energy. Do not claim preservation of accuracy merely because a difference is not statistically significant.

Current status: no validated pre-verification uncertainty trigger is established by the current experiments. A rule that accepts or rejects a correction after two checks does not, by itself, avoid those checks. Semantic entropy, token entropy and verbal confidence are candidate approaches discussed by the review, not implemented capabilities or mandated choices.

## RQ4 Resource cost and efficiency

What additional inference time and energy does each verification strategy require, and what accuracy–cost trade-offs does it offer under documented local hardware conditions?

Basis: the proposal's primary objective and the literature review's energy-aware evaluation contribution.

Evaluation: compare complete methods, including generation, uncertainty estimation, all verification calls and any required decision computation. Predefine measurement boundaries, hardware coverage, loading/warm-up policy, background conditions, repetitions and aggregation. Report energy per question and time per question alongside accuracy and paired changes; report accuracy–cost plots without assuming that verification is more efficient. If repairs do not exceed damages, do not present an energy-per-additional-correct-answer ratio as a meaningful efficiency gain.

Estimate electricity-related CO2e as a secondary derived quantity using a documented location- and period-specific carbon intensity. Separate measurements from estimates and report uncovered components. This is not a hardware lifecycle assessment.

Current status: request timings exist. Energy measurement and the measurement pilot remain outstanding. Available power readings alone are not an integrated experiment-energy measurement.

## RQ5 Variation across small models

To what extent do the observed accuracy–cost trade-offs and the effectiveness of selective verification vary across the selected small local language models?

Basis: the proposal's multiple-model scope and the literature review's small-model focus.

Evaluation: select and freeze several feasible models before final evaluation, preferably three if hardware and schedule permit; record exact model identities, parameter counts, quantization and runtime configuration. Use the same held-out question set and a predefined development-only threshold-selection procedure. Report each model separately. The final roster and number of runs are not yet fixed.

Current status: the new diagnostics use only qwen2.5:3b-instruct. Claims about several models are not yet supported.

## Scope decisions that require explicit resolution

1. **Model-size boundary.** The title says sub-7B, other passages say at most 7B, and the proposal lists 8B and 9B models. These are inconsistent. Proposed resolution: retain the title's strict below-7-billion scope and select models within it; otherwise revise the title and scope explicitly.
2. **Task format.** The proposal promises short answers and factual/reasoning/code datasets; current experiments use a binary A/B adaptation of TruthfulQA. Proposed manageable scope: make binary-choice factual QA the primary evaluation and state this limitation in the thesis. If broader task coverage remains required, it needs a separate prospective dataset and evaluation plan. The narrowing is not recorded here as already approved.
3. **Adaptive verification.** Retain pre-verification selection as a core research question to match the corrected literature review. Dropping it requires revising the stated contribution; correction acceptance is not a substitute.
4. **Quantization and prompt compression.** The proposal asks for their effects. A fixed quantized model cannot answer this comparison. Proposed scope reduction: treat fixed quantization as an operating condition and move comparative quantization/compression experiments to future work, subject to agreement on scope.
5. **Fresh context.** Define the implemented guarantee as a new request with an explicit message list excluding the generation history. The literature review's assertion about resetting the physical KV-cache is stronger than the currently demonstrated implementation; revise that wording or verify the stronger guarantee. Do not claim independent errors or reduced error correlation merely from fresh requests.
6. **Expected gains.** The proposal's 5–15% accuracy and approximately 1.3×/2× energy figures are expectations, not findings or stopping targets. No positive result is required for completion.
7. **Comparisons with large models.** Published gains on other tasks and setups can provide discussion context, but they are not a matched experimental comparison. Do not claim comparable gains without a compatible design.

## When to stop experimenting

The stopping boundary is completion of a frozen evaluation plan, not attainment of a favourable result.

1. EXP-005 is complete (17 November 2026); review its results and the existing diagnostics before specifying EXP-006. Add further diagnostics only for a specific unresolved validity issue, with the question and call budget written in advance.
2. Define the final verification design, any consistency-based correction rule, the uncertainty signal, and a bounded development procedure. Fix the allowable configurations and development budget before searching further. These numerical limits remain to be specified.
3. Complete an energy-measurement pilot and resolve the scope decisions above. Freeze the model roster, all method settings, thresholds, accuracy-loss margin, metric definitions, uncertainty/statistical procedures, run order, repetitions, invalid-output rules and technical-failure recovery policy.
4. Run the planned held-out evaluation on the reserved 490 questions under the agreed benchmark scope. This document does not authorize reading those questions during development.
5. Stop collection when all planned runs have completed or documented technical failures have been handled under the frozen policy. Negative or inconclusive outcomes are valid results. Any extra study after examining held-out outcomes must be labelled exploratory; the same held-out set cannot be reused as fresh confirmation after tuning.

RQ2 is primarily addressed in development; RQ1, RQ3, RQ4 and RQ5 require the final evaluation. CO2e estimation uses the collected energy results and does not require separate model generations. A precise remaining run count cannot be stated until the model roster, methods and repetition policy are fixed.
