# CCR-Lite experiment roadmap through thesis completion

Created 15 November 2026. Status last updated 20 November 2026. This is the working plan as of that date. Proposed budgets and criteria require prospective documentation before each run. Supervisor approval of changes was still pending.

Basis for the plan: [research questions](../THESIS_RESEARCH_QUESTIONS.md), [thesis objectives](../THESIS_OBJECTIVES.md), [original proposal](../../Thesis%20title) and [literature review](../../Literature%20Review%20-%20Corrected.docx).

## 1. What constitutes a completed study?

Five questions guide the study. Does verification help? How sensitive is it to the presentation of the options? Can it run selectively? What do the methods cost in time and energy? Do findings transfer across small models?

Each stage should produce data, a comparison and a conclusion. A null effect, lower accuracy or no savings are valid outcomes. The original proposal’s anticipated 5–15% accuracy gain and energy multipliers are neither targets nor reasons to extend collection.

Planned sequence: EXP-006 → EXP-007 → EXP-008 → EXP-009 → final protocol freeze → EXP-010 → EXP-011 → results chapter.

### Position on 20 November 2026

EXP-004, EXP-005 and the documented EXP-001-R1 repeat were complete. The next step was a separate, bounded protocol for EXP-006. Collection for EXP-006 was pending. Repeating completed stages requires a specific technical reason.

The author reported sending [Report 003](../reports/Progress_Report_003_EXP004_EXP005.docx) and [Report 004](../reports/Progress_Report_004_EXP001_R1.docx) to the supervisor. There was no recorded response or scope approval at that date.

## 2. Completed work

| Work | Status at the time | Role in the thesis |
|---|---|---|
| EXP-001 | Complete | Initial assessment of benefits and damage from always-on checks |
| EXP-001-R1 | Completed 20 November, with 100 pairs, 200 main requests and 3 warm-ups | Full logs and model digest. Accuracy went from 68% to 66%, with 17 repairs and 19 damages. [Analysis](../results/exp_001_r1/processed/analysis.md) |
| EXP-002, EXP-002-C1 | Complete | Sensitivity to option order and letter assignment |
| EXP-003 | Complete | Repeatability under the conditions studied |
| Offline agreement rule | Exploratory analysis of the historical 100 questions complete | Motivation for the rule. Independent confirmation remains necessary. |
| 300/490 split | Prepared | 300 development questions and 490 for final testing |
| BASE-DEV-v1 dev_v1_001 | Complete | Historical series with limited environment records. The newer series uses a separate baseline. |
| BASE-DEV-v1 dev_v1_002 | Complete, 196/300 correct | Baseline answers for the current series |
| EXP-004 dev_v1_002 | Complete | Candidate and instruction effects. [Analysis](../results/exp_004/processed/analysis.md) |
| EXP-005 dev_v1_002_kernel43 | Completed 17 November 2026 | Letter and position effects. The analysis accounts for the kernel amendment and differing model-placement snapshots. [Analysis](../results/exp_005/processed/analysis.md) |
| Energy, adaptive triggering and multiple models | Incomplete | Required work on the proposed main route |

Retain historical data under their original role. Renaming or reanalysing them cannot turn them into an independent test.

## 3. Scope decisions before final evaluation

The proposed core covers binary factual questions, three local models strictly below 7 billion parameters, fixed quantization, and baseline, always-on and selective verification. Three models are the target. If only two are available, document that and limit generalization accordingly.

The original proposal also covered free-form answers, reasoning, code, quantization comparisons and prompt compression. Excluding them still requires agreement. Section 12 describes conditional work to retain them. The core route alone does not fulfil those commitments. Settle scope before opening the final set.

Select models by size, local availability, a common interface and measurable execution conditions. Held-out accuracy must play no part in selection. Record exact versions, weight hashes, quantization, context, generation settings and CPU/GPU conditions.

## 4. EXP-005 — option letters and positions

Completed 17 November 2026. The `dev_v1_002_kernel43` archive contains 1,200 valid scored replies, 0 invalid replies and 3 warm-ups, using the original `dev_v1_002` candidates. The [analysis](../results/exp_005/processed/analysis.md) documents the kernel change and model-placement snapshots.

The 17 November update records 1,200/1,200 valid responses. The A−B contrast was −31.50 percentage points [−36.07, −26.94]. First minus second position was −8.17 points [−12.54, −3.83]. The design below describes the completed run. EXP-006 was next. Any reuse of EXP-004/005 must account for environment differences. [EXP-005 details and limitations](EXP-005.md)

**Question (RQ2).** Do letters A/B and option positions change which answer the verifier chooses by meaning? How often do checks agree across presentations?

**Design.** Apply the existing v1 protocol to 300 development questions in four layouts (O, S, C1, C2), with 1,200 scored requests and three warm-ups. Use dev_v1_002 candidates and its completed EXP-004. Verify compatibility before running and retain protocol v1.

**Comparisons.** Estimate letter and position contrasts, semantic disagreement for six layout pairs, accuracy, repairs, damages and verdict contradictions. Compare EXP-004 L+ with EXP-005 O descriptively.

**Expectation.** Presentation may explain some disagreements. Small contrasts are informative but cannot establish full invariance.

**Outputs and completion.** Deliver EXP-005.md, raw data, processed results, figures, interval estimates for the contrasts, and choice and transition plots. Account for all 1,200 requests and finish the specified analysis. This run supports no energy claims. Do not add wording variants to improve the score.

## 5. EXP-006 — verifier selection and acceptance of corrections

The next stage at the roadmap date. A separate protocol and collection were pending.

**Question (RQ1–RQ2).** Can agreement reduce damage to initially correct answers, and which verifier should be carried forward?

**Design.** On 300 development questions compare at most four prespecified configurations: legacy or neutral instruction, each with a single check or a two-check agreement rule. Reuse EXP-004/005 only for identical requests, candidates and conditions. Collect missing calls separately and distinguish replay from new inference.

A single check returns its valid selection, falling back to the baseline on an invalid reply. Two checks use original and swapped layouts and change the candidate only on agreement by meaning. If a verdict is used, specify how contradictions between verdict and choice are handled. Record the rules before collecting new data.

**Budget.** At most 1,200 new verifier calls on the current model, plus documented warm-ups. A higher budget requires a justified revision.

**Selection.** Rank by highest development accuracy, then fewest damages, then fewest verifier calls. Retain every configuration’s results. Selection on previously examined data gives an optimistic estimate and needs independent testing.

**Expectation.** Agreement may prevent damaging changes, miss useful repairs and increase costs. A single check may perform better.

**Outputs and completion.** Freeze one verifier V, its prompts, acceptance rule and number of calls k per verification. Tabulate accuracy, repairs, damages and calls. A two-call verifier (k=2) consumes both calls. Carry the selected V unchanged into final testing. If all options underperform the baseline, report that and evaluate the prespecified choice without extending the search.

## 6. EXP-007 — energy measurement and model feasibility pilot

**Question (RQ4–RQ5).** Can the local system, including the Ollama process, be measured under comparable conditions across models?

**Design.** Before inference, identify available counters and document coverage: whole-machine wall meter or specific CPU/GPU components. Distinguish estimates, component readings and wall measurements. Record access permissions and driver changes separately when implemented.

Select 30 development questions deterministically by ID before seeing new results. Run baseline and baseline+V three times on each of three candidate models. Run one method at a time, use the same loading and warm-up policy and balance method order. Before each series record power source, profile, model placement, background load and available temperatures and clock speeds.

Prespecify the measurement window, sampling interval and allowable gaps. Integrate power over time or difference cumulative energy counters with wraparound handling. Elapsed time alone is insufficient to derive joules. Record idle measurements separately. Report total energy within the stated boundary as primary and idle-subtracted energy as supplementary.

**Budget.** For M models and k calls per V, allow 30 × 3 × M × (2+k) calls excluding warm-ups. M=3 and k=2 gives 1,080. Fix warm-up counts in the pilot protocol.

**Expectation.** The measurements may distinguish method costs. Incomplete or unstable sensors are legitimate pilot findings and limit claims about whole-system energy.

**Outputs and completion.** Produce ENERGY_MEASUREMENT_PROTOCOL.md, instrument limitations, raw time series, unit and gap checks, variation across repeats and the final model list. Allow one prespecified repeat after correcting a measurement defect and retain both pilots. Use consistent measurement boundaries including the server, and select final repetition counts from pilot evidence. If measurement proves infeasible, the energy objective remains open pending another instrument, different hardware or an agreed change to the claim.

## 7. EXP-008 — uncertainty signals and selective verification

**Question (RQ3–RQ4).** Before running V, can we identify answers likely to benefit and recover the cost of obtaining the signal?

**Design.** Study at most two signals on 300 development questions. The first is answer probability or entropy if the server provides valid values. The second is agreement of two additional independent generations, including their full cost. If the first signal is unavailable, prespecify a named replacement or retain just one signal. Binary agreement is distinct from full semantic entropy for free text.

Compute signals before V from the question and permitted generation outputs. Use reference answers only for offline evaluation. A verifier output cannot trigger the call that produced it. Obtain baseline and fixed-V outputs for three models, allowing reuse of strictly compatible development archives. Evaluate separately whether a signal predicts baseline error and whether it predicts a beneficial change.

**Bounded selection.** Use at most two signals and five thresholds per signal, targeting verification rates of 10%, 25%, 50%, 75% and 100% on development data. Ties may yield identical rates. Record the threshold comparison and observed rates. Freeze numeric thresholds before held-out testing.

The proposed acceptable accuracy loss against always-on verification is 2 percentage points. Discuss and justify this tolerance before policy selection and held-out access. Among qualifying development configurations, minimize measured total cost with a predefined tie-breaker. Development selection alone cannot establish statistical preservation of accuracy.

**Budget.** At most two extra signal generations per item, up to 1,800 calls across three models. Allow up to 300 × M × (1+k) baseline and verifier calls, less compatible reuse. Measure the selected signal’s energy on the fixed 30 pilot questions with three repeats, accounting separately for warm-ups and all calls.

**Expectation.** Uncertainty may direct checks usefully, but extra generations may consume all savings. Finding no economical signal is an acceptable outcome.

**Outputs and completion.** Record signal, per-model thresholds, actual rates, accuracy, signal cost and total policy cost. Plot verification rate, accuracy and energy. If all policies miss the constraint, use a predefined fallback to select the closest and report the missed target. Freeze one selection algorithm across models, allowing prespecified model-specific development calibration, and retain the full table of candidates.

## 8. EXP-009 — adaptive-policy control and full comparison rehearsal

**Question (RQ3–RQ5).** Does the signal improve on assigning the same number of checks at random? Is the system ready for final evaluation?

**Methods.** B returns the baseline. A always runs V. S triggers V from uncertainty. R assigns V randomly at the frozen development rate of S. Freeze R’s generator and seed independently of answers and references. R skips signal computation and may cost less than S. Report the actual difference.

**Design.** Run the full cycle on 30 fixed development questions for every model. Check that prompts exclude references, triggering precedes V, all calls and measurements are counted, the analysis runs and invalid replies remain in the data. Use this rehearsal to check implementation. Accuracy on these 30 questions must not drive threshold changes.

**Budget.** One full pass per method and model, plus fixed warm-ups. Apply the section 10 formula with N=30 and r=1. Allow one corrected repeat only after identifying a technical defect and preserve the original.

**Expectation.** The pipeline should perform the comparison correctly. If S fails to outperform R, the rehearsal provides no evidence of useful targeting. Follow the frozen plan for the final run.

**Outputs and completion.** Deliver verified code, a sample full report, measured costs per method and a log of corrected defects. Resolve measurement, reference leakage and cost-accounting issues before final evaluation. Do not tune on final data.

## 9. Before EXP-010 — freeze the final protocol

Create FINAL_EVALUATION_PROTOCOL.md and record its version in Git before reading held-out questions or answers. Specify:

- Agreed task scope and final model roster.
- B/A/S/R, exact prompts, V, signals, thresholds, seeds and tie rules.
- Metrics and one primary contrast, S−A, for accuracy and total energy. Prespecify A−B and S−R as secondary comparisons.
- Practical accuracy-loss tolerance, paired interval method and criterion for concluding that accuracy is preserved.
- Treatment of multiple model-level conclusions, such as simultaneous intervals or a correction chosen before collection.
- Question groups in uncertainty estimates. Repeats of a question do not provide additional independent questions.
- Hardware measurement boundaries, warm-up, loading, repeats, block order and background conditions.
- Policies for invalid replies, failures, retries, missing readings and configuration changes.
- Full request schedule and completion criteria.

Three final repeats are proposed if the pilot supports them. Document any pilot-based change before opening the held-out set. Do not add repeats after seeing results to obtain significance.

A nonsignificant difference cannot establish preserved accuracy. To claim an acceptable loss, the lower bound of the planned S−A interval must exceed −δ. A wide interval leaves the result inconclusive. The available 490 items may give inadequate power for δ=2 percentage points. Assess this limitation in advance.

## 10. EXP-010 — independent evaluation on 490 questions

**Question (RQ1, RQ3, RQ4, RQ5).** Evaluate accuracy, repairs, damages, verification rate, time and energy for B/A/S/R on the selected models.

**Design.** Open all 490 questions only after the protocol freeze. The proposed three models × four methods × three repeats give 36 full passes. Measure the complete path from question to final answer, including the baseline and signal. Offline rescoring of shared answers serves a different purpose from these end-to-end energy runs.

Balance model and method order across blocks and randomize it in advance. Log full replies, intermediate decisions and time series. Specify reproducible loading and cache behaviour. A fresh message list does not guarantee a physical KV-cache reset. Keep CPU and GPU conditions distinct.

Pair results by question ID. Report any differences between baseline generations in separate end-to-end methods. Count repairs and damages against each method’s own initial answer.

**Call budget.** Let N=490, M=3, r=3, k be V’s call count, u be extra signal calls per item, and qS and qR be the observed fractions triggering V. Excluding warm-ups and recovery, the total is:

N × M × r × [4 + u + k × (1 + qS + qR)].

The per-item costs are B=1, A=1+k, S=1+u+kqS and R=1+kqR. With k=2 and u≤2, the upper bound is 52,920 calls on the same question set. For a signal embedded in generation, u=0, but its effect on generation and timing still counts. Refine the estimate after selecting V and the signal. Account for warm-ups, failures and overhead separately.

**Expectations.** A may raise or lower accuracy. S may reduce verification frequency without saving total energy. Effects may vary across models. Every outcome is informative.

**Outputs and completion.** For each model report a method table, paired changes and intervals, repairs, damages, invalid rate, verification rate, joules and time per question, total costs, and accuracy versus energy and time plots. Compare S with R. Include all planned variants and repeats. Complete every pass or identify technical failures and apply the prespecified policy. Do not retune and claim success on the same 490 questions.

## 11. EXP-011 — CO2e and final analysis

**Question.** What electricity-related emissions follow from the measurements, and what recommendations do the data support?

**Design.** Document the electricity carbon-intensity factor for the experiment’s place and period, with source and date. For E joules, kWh = E / 3,600,000. Grams CO2e = kWh × intensity in g CO2e/kWh. If measurement covers selected components, restrict the estimate to those components. A device life-cycle estimate requires different evidence.

Synthesize results and limitations across the five research questions. Report energy advantages alongside accuracy. If the gain in correct answers is zero or negative, energy per additional correct answer cannot establish a benefit. Treat comparisons with publications using other tasks as discussion.

**Outputs and completion.** Deliver CO2e tables, final figures, answers to RQ1–RQ5, limitations, practical advice on when verification is justified and the results chapter. No further model calls are required. Trace each conclusion to a table or experiment, include negative and inconclusive findings and document methods and measurements sufficiently for reproduction.

## 12. Conditional extensions from the original proposal

Add these branches before the final freeze if their commitments remain in the agreed scope. Each requires a separate decision to run.

| Branch | Design | Proposed bounded scope | Outputs |
|---|---|---|---|
| EXT-Q, quantization | Compare the same model at two quantization levels with identical questions, prompts and methods B/A. Record offload and memory. | 100 fixed development questions × 2 quantizations × 2 methods × 3 repeats | Accuracy, energy, time and memory, isolating quantization from model replacement |
| EXT-P, prompt compression | Compare the full instruction with one prespecified shorter equivalent. Include compression cost if performed online. | 100 development questions × 2 instructions × method A × 3 repeats | Token length, accuracy, energy, time and possible quality loss |
| EXT-T, free-form answers, reasoning and code | Use separate fixed sets. Use a rubric and independent assessment for factual answers, a prespecified check for reasoning and isolated tests for code. | Per retained task type: 50 development and 100 separate test examples, 3 models, B/A/S and 3 repeats. Choose sources and rubrics before collection. | Task-specific findings requiring measurements beyond binary A/B results |
| EXT-C, context separation | Compare verification with and without conversation history, keeping candidate and other conditions fixed. | 100 development questions under two conditions, with independent confirmation through a separately prespecified final contrast | Estimate the role of available history before making causal claims about context reset |

EXT-Q/EXT-P development work is exploratory. If it supports primary thesis claims, include the relevant contrasts prospectively in the final protocol and increase the published budget. The main 52,920-call budget excludes all extensions.

## 13. Common rules and result format

Before each stage, create a separate EXP-XXX.md specifying question, comparisons, data, configuration, budget, analysis and stopping rule. Then provide raw/, processed/, figures/ and a short README. Preserve original archives. Track programs and protocols in Git. At the roadmap date results/ was excluded from Git, so results required separate backups.

Retain invalid responses. Never repeat a successful request to obtain a more convenient answer. On communication failure, pause the stage, follow the prespecified recovery policy and count resources consumed. For a code defect, retain the original run, document the correction and label the corrected run. Keep warm-ups separate from experiments.

Preserve compatibility with v1 archives after EXP-005. Implement later capabilities in a new version with explicit dependencies. Completed experiments do not require rewriting.

## 14. Completion criteria

Experimental work is complete when EXP-005 through EXP-011 cover the agreed scope, all planned models and methods have been considered, usable resource measurements and independent evaluation are complete, and the research questions have written answers. Report unsuccessful measurement or adaptive-policy outcomes without starting an open-ended series of retries.

To complete the thesis, reconcile the revised wording with the original proposal and literature review, write up methods, results and limitations, check tables and references, and prepare the final supervisor report and defence materials. These are writing tasks and require no additional model runs.
