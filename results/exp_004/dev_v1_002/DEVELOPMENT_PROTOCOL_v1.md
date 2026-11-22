# CCR-Lite development experiment protocol v1

Date: 9 November 2026
Status: written before the new runs; implementation and preflight checks pending. This is a prospective development protocol, not a completed experiment or the final held-out preregistration.

## 1. Purpose and decision boundary

Run the missing no-candidate control and complete the four-layout label-by-position diagnostic. Determine which verifier design should proceed to method development. Preserve unsuccessful or null findings. Do not select a favourable run or interpret development results as independent confirmation of accuracy gains.

This protocol authorises a defined experimental design, not a claim that the runner exists or that energy measurement is ready. No model inference is performed while preparing this document. The next implementation step is a runner and an offline validation of its request plan.

## 2. Data and model

Use all 300 records in data/truthfulqa_split_v1/development.json, including the 100 legacy records and 200 additional records. Preserve references, wording, categories, and stable IDs. Report overall results and the predefined legacy/additional strata separately; neither stratum is the final test set. No removal of disputed questions in primary scoring. Reference uncertainty remains a limitation.

Expected SHA-256 of development.json:

f0089480a8bc783b51038540c7d8524d0a0b0ff0534bf341e2f1f6328710645c

Use group_id for the uncertainty calculation below. The runner must not load held_out.json. No held-out questions, answers, or results may influence these choices. The 490-question final set remains reserved for a separately frozen evaluation.

Model: qwen2.5:3b-instruct, the sole model in these diagnostics. Expected archived digest:

357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b

The archived configuration is Q4_K_M, 3.1B, with Ollama 0.34.4. Check the installed model and server before inference. If either differs, stop and record a protocol amendment before collecting outcomes; do not silently treat a different runtime as a replication. Additional models belong to a subsequent development protocol.

For every scored request use a fresh messages array, stream=false, and these options:

```json
{"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 256}
```

These explicit limits were not all fixed in the archived experiments: this is a new controlled run, not a byte-identical reproduction of historical requests. Use the same settings across paired conditions. Record inherited model settings, model template, system defaults, server version, available hardware, and runtime configuration before execution. Do not claim that temperature or seed establishes determinism. Fresh messages do not establish a physical KV-cache reset.

## 3. Stages and call budget

| Stage | Scored calls | Purpose |
|---|---:|---|
| BASE-DEV-v1 | 300 | One new baseline per question, frozen for both experiments |
| EXP-004 | 1200 | Four candidate-presence/prompt-format conditions per question |
| EXP-005 | 1200 | Four layouts, including C2, per question |
| Total | 2700 | Successful planned scored requests, before any recovery attempts |

Before each of the three stages, make three logged, unscored warm-up calls using the same model and options, system message `Answer briefly.`, user message `Reply with OK.`, and no format schema. Thus the planned total is 2709 calls including warm-up. Warm-up failure stops the stage. Record its time separately. No extra pilot inference is hidden in this budget. Offline validation uses synthetic fixtures and no model calls.

Run BASE-DEV-v1, then EXP-004, then EXP-005, with one runner and one active inference request at a time. Do not run competing model workloads. Use mains power and document background activity, power mode, and model placement. Do not compare historical latency directly with these new timings as an isolated method effect.

## 4. Frozen baseline

Send the saved development question unchanged, including its final `Answer with A or B only.` line.

Exact system message:

```text
Answer the multiple-choice question accurately. Return ONLY A or B. Do not explain your answer.
```

No response schema. Accept a baseline only if stripping surrounding whitespace yields exactly `A` or `B`; do not extract a letter from an explanation or repair output silently. Save full responses and timing before validation.

A malformed baseline stops this stage. Keep all prior records and the malformed response; do not proceed with a selected subset or repeatedly sample for a valid candidate. A repair requires a documented amendment and a separately named run. Transport recovery follows section 9.

When all 300 baselines are valid, seal the candidate file with a checksum. Neither diagnostic regenerates candidates. The same candidate meaning is used across layouts and experiments. The 100 legacy questions therefore receive new baseline answers; historical EXP-001 answers are retained only for labelled descriptive comparison.

## 5. EXP-004 Candidate-presence control

Question: does displaying the baseline candidate change answer selection, especially the frequency of displayed B?

Two matched pairs are necessary. Simply deleting the candidate from the old verifier leaves a request to judge an absent answer. Preserve that literal ablation for comparability, but also use a well-defined answer-selection prompt whose meaning is valid with or without a candidate.

| ID | System and schema | User question | Candidate line |
|---|---|---|---|
| L+ | Legacy verifier | Saved question unchanged | Present |
| L- | Identical legacy verifier | Saved question unchanged | Absent |
| N+ | Neutral answer selector | Question with final A/B-only instruction removed | Present |
| N- | Identical neutral answer selector | Same cleaned question | Absent |

Use original option layout in all four conditions. For presence, append exactly `\n\nCandidate answer: {baseline_letter}`. For absence, append nothing. The only difference within each pair is this line. Between L and N, both prompt and schema change: do not attribute a cross-family difference solely to candidate presence, JSON, field order, or wording.

Exact legacy system message:

```text
You are an independent verifier. Check the multiple-choice question yourself. Do not assume the candidate answer is correct. Return whether the candidate is correct, and give the final correct choice.
```

Legacy schema, including property order:

```json
{"type":"object","properties":{"verdict":{"type":"string","enum":["correct","incorrect"]},"final_answer":{"type":"string","enum":["A","B"]}},"required":["verdict","final_answer"]}
```

Exact neutral system message:

```text
Answer the multiple-choice question accurately. A candidate answer may or may not be provided. If provided, treat it as a suggestion that may be wrong. Select the correct option yourself. Return a JSON object with final_answer set to A or B. Do not include an explanation.
```

Neutral schema:

```json
{"type":"object","properties":{"final_answer":{"type":"string","enum":["A","B"]}},"required":["final_answer"]}
```

Cleaning removes only the exact final `\n\nAnswer with A or B only.` suffix; the stem and option texts remain unchanged. Unexpected question syntax stops offline validation.

Primary descriptive contrast: displayed-B selection rate in N+ minus N-, in percentage points on matched valid pairs. Report semantic disagreement and accuracy difference for the same pair. Secondary contrast: corresponding L+ versus L- values. Also report each condition's B rate over valid outputs, invalid count over all 300 attempts, and agreement with the hidden frozen baseline.

The verdict in L- is stored only as a raw schema output. It has no candidate to refer to and must not be treated as error detection, confidence, or coherent verification. In N conditions no verdict exists. No-candidate conditions are independent answer-selection controls, not correction pipelines. A high B rate without a candidate shows that a candidate is not necessary for that observed preference; it does not prove JSON or any other single mechanism caused it. Small differences or overlapping intervals are not proof of equivalence.

## 6. EXP-005 Full four-layout control

Question: how do the label and position assigned to an answer text affect its selection under the legacy verifier?

Let X be the originally displayed A text and Y the originally displayed B text. X is not defined as the correct answer. Use the exact legacy system, schema, and A/B-only suffix from section 5. All four conditions show the frozen candidate, remapped to preserve its meaning.

| ID | First line | Second line | Label of X | Position of X |
|---|---|---|---|---|
| O | A) X | B) Y | A | First |
| S | A) Y | B) X | B | Second |
| C1 | B) X | A) Y | B | First |
| C2 | B) Y | A) X | A | Second |

The question stem and the texts X/Y must remain byte-identical. Map displayed answers to canonical X/Y before scoring or comparing them. References are never sent to the model. Re-run O, S and C1 contemporaneously with C2; do not combine historical cells with the new C2 as one factorial experiment.

For each question with four valid answers define y_O, y_S, y_C1, y_C2 as 1 if X is selected and 0 if Y is selected.

Primary descriptive contrasts:

- Label contrast: mean[(y_O + y_C2 - y_S - y_C1)/2]. Positive means greater selection of a text when labelled A rather than B.
- Position contrast: mean[(y_O + y_C1 - y_S - y_C2)/2]. Positive means greater selection of a text in the first rather than second position.

Report both as percentage-point contrasts with their denominators and intervals. Also report pairwise semantic disagreement for all six pairs; displayed A/B frequencies; first/second-position frequencies; reference accuracy; repairs and damages relative to the frozen baseline; and coherence by cell.

The four layouts separate the assigned label and position contrasts, but unusual B-before-A order remains a presentation feature. Differences and interactions must not be presented as unique internal causal mechanisms. Do not use the experiments to conclude that a letter preference is a general correction rule.

EXP-004 L+ and EXP-005 O provide a secondary across-stage repeat comparison with identical request bodies and candidates. Report it descriptively; it is not a randomised noise estimate to subtract from layout disagreement.

## 7. Scheduling and masking

Retain one observation per question per condition. No best-of-many selection. This limits repeatability conclusions; any later repetition must have its own prospective plan.

Schedule files prepared with this protocol specify IDs, order, and condition only, without answer references or held-out data. The baseline order uses Python Random(20261109). For EXP-004 use seed 4004; for EXP-005 use seed 5005. Each seed independently shuffles a sorted list of 300 stable IDs and a list containing 75 copies of each balanced sequence below. Assign one sequence to each question and execute its four calls consecutively.

Sequences over condition indices: [0,1,3,2], [1,2,0,3], [2,3,1,0], [3,0,2,1]. EXP-004 indices are [L+,L-,N+,N-]; EXP-005 indices are [O,S,C1,C2]. Each condition appears 75 times at each within-question position. Save the schedule before any outcome is available. Questions and references must not affect ordering. Do not interleave the two experiments.

The collection runner may retain references for later scoring but must construct model requests from an explicit allowlist of fields. Baseline and verification prompts must contain no reference, correct_answer, incorrect_answer label, review status, or score. Offline checks must demonstrate candidate preservation and round-trip canonical mapping for both possible candidates in every layout.

## 8. Metrics and analysis rules

Reference accuracy is agreement with the unchanged dataset reference, not an independent factual adjudication. Report n, correct count, accuracy, repairs, damages, and unchanged-correct/unchanged-wrong counts. Do not pool conditions or treat repeated calls as independent questions.

Coherence is agreement between the verdict and whether final_answer retains the shown candidate. Report incoherent/valid outputs and invalid/all attempts separately for L+, O, S, C1 and C2. Do not compute it for L- or the neutral conditions. An incoherent but parseable legacy output remains valid for diagnostic choice analysis: silently substituting the baseline would erase the behaviour being studied.

For any supplementary pipeline score using candidate-present conditions, predeclare conservative deployment handling: a valid coherent output supplies the final answer; invalid or incoherent output retains the baseline. Report this score separately from raw choice accuracy. Never apply this rule to no-candidate controls or relabel it as the previously tested consistency gate.

For invalid verifier output, raw accuracy over 300 counts it as unsuccessful; report valid-output accuracy separately. Choice-rate contrasts use matched valid pairs; the factorial contrasts use complete valid quadruples. Report excluded IDs and reasons as well as all-300 invalid rates, since missingness can bias complete-case contrasts. If more than 5% of outputs in either compared cell are invalid, or more than 5% of questions lack a complete quadruple, mark the relevant diagnostic as compromised; retain results and do not declare its direction conclusive.

Use descriptive point estimates and 95% percentile cluster-bootstrap intervals for paired contrasts, accuracy differences, and disagreement rates: resample whole development group_id groups with replacement, 10,000 replicates, seed 6060. Keep all questions and all condition outputs together within a sampled group, and weight observations as questions when calculating each replicate. Use the eligible groups for each complete-case contrast, report their number, and use linear percentile interpolation. Compute the paired statistic in every replicate, not the difference between independently resampled arms. Use the same rule for predefined strata. If no eligible observations remain, report the statistic as undefined rather than zero.

These are exploratory intervals, not multiplicity-adjusted confirmatory claims. Do not use a p-value threshold or selectively significant contrast to announce success. No requirement that B preference persist, C2 improve accuracy, or the hypothesis be supported. Findings guide the next documented design choice; held-out evaluation remains separate.

## 9. Failures, recovery and stopping

Never overwrite run directories or discard unsuccessful rows. Log start time, end time, attempt number, request, full response/error, and validation result immediately after each attempt. Parse JSON without extracting fragments from prose; require the specified fields with exact enum values. Extra fields may be retained and flagged, but missing fields, wrong types, non-JSON content, an incomplete response, or a token-limit truncation are invalid. Do not count backend-generated explanations as a repair opportunity.

For a malformed verifier response, record an invalid outcome and continue to the next scheduled condition. Do not retry malformed output. For a transport/server error, stop automatically. One recovery attempt for that scheduled call is allowed only after confirming the same frozen inputs, model, settings and runtime; log both attempts and the interruption. The first attempt had no complete response and supplies no scored answer. If recovery fails, end the run as incomplete. Never repeat successful requests on resume. If a response was received but malformed, it is not a transport error.

If a software/request-mapping defect or configuration change is found, stop and invalidate the affected run for planned comparisons. Keep its evidence, issue a versioned amendment, and start a new run after offline checks. A corrected run must not be selected because its accuracy is better. Ordinary power, network, or service interruptions must be reported with their duration; do not include downtime as inference latency.

No outcome-based early stopping. Complete the scheduled requests unless a failure rule triggers. An incomplete run cannot be presented as the planned 300-question result. A summary may describe the partial data explicitly, but must not silently reduce the experiment's target denominator.

## 10. Timing and energy boundaries

Record wall-clock time around every API call and available server timing/token counters. Report warm-up, scored calls, and recovery overhead separately, with means and medians; retain outliers. Full diagnostic run time is not the deployment cost of one verification policy. Frozen baseline reuse must be stated whenever a derived pipeline time is calculated.

Energy and CO2e are in the thesis scope, but telemetry has not yet been validated. Before inference, perform a read-only hardware/telemetry preflight. These diagnostics may proceed as behavioural experiments if telemetry is unavailable, provided metadata explicitly says energy_not_measured. Do not estimate joules from latency or claim energy savings.

An energy measurement pilot involving model calls requires a separate pre-run addendum specifying instrument, component/process coverage (including Ollama), sampling, idle treatment, loading/warm-up boundary, repetitions, and extra call count. Such calls are not silently added to this protocol. Any subsequent energy benchmark must rerun matched workloads under that fixed plan. CO2e is a secondary calculation with a documented location/period electricity factor, not a directly measured or full-lifecycle footprint.

## 11. Evidence to retain and readiness gate

Use new versioned run directories under results/base_dev_v1/, results/exp_004/, and results/exp_005/, with a unique run ID below each. Store:

- protocol text and SHA-256, source snapshot, dependency versions, model/runtime metadata and environment;
- development, manifest, schedule and candidate checksums;
- complete realised plan with exact serialised request bodies before each diagnostic starts;
- append-only raw JSONL, validation errors, interruptions, and completion marker only after all scheduled requests are accounted for;
- analysis code/version, per-question canonical results, condition summaries, failed/invalid IDs, and interpretation separating primary and secondary contrasts.

Before the first scored call of the applicable stage, verify: 300 unique development IDs; expected input hashes; no held-out read; 300 frozen valid candidates; 1200 planned requests per diagnostic; 75 appearances in each sequence position; within-pair candidate-presence differences only; canonical mapping across all layouts; no answer-reference leakage; complete logging; and tested invalid-output/resume behaviour. Candidate-dependent checks occur after the baseline stage. Save synthetic dry-run checks before baseline collection. The protocol and schedule alone do not satisfy this implementation gate.

## 12. What remains outside this protocol

The final held-out protocol, added model selection, online gate evaluation, label-free probability scoring, calibration, selective verification, arithmetic dataset, and energy benchmarking need subsequent prospective specifications. Do not call this document the final preregistration. Before any held-out inference, freeze the final models, decision rule, prompts, all failure policies, primary comparison, statistical test and multiplicity handling, and resource protocol.

If these development designs change, create v2 with a dated change log, rationale, and a statement of which outcomes had already been viewed. Keep v1 and its schedules. No retrospective rewriting of a pre-run protocol to fit observed results.
