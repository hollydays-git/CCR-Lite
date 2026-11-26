# EXP-002-C1 — Paired label-only diagnostic results

Complete pairs: 100
Successful calls: 200

| Metric | Value |
|---|---:|
| pairs | 100 |
| successful_calls | 200 |
| semantic_disagreements | 32 |
| semantic_disagreement_percent | 32.0 |
| verdict_disagreements | 37 |
| historical_answer_disagreements | 4 |
| historical_verdict_disagreements | 4 |
| disagreement_same_displayed_B | 28 |
| disagreement_same_displayed_A | 4 |
| same_label_pairs | 32 |
| same_text_position_pairs | 68 |
| original_correct_labels_swapped_wrong | 20 |
| original_wrong_labels_swapped_correct | 12 |

Original accuracy: 67.0%.
Exchanged-label accuracy: 59.0%.

Candidates are frozen from EXP-001. Accuracy uses original references.
Semantic disagreement does not depend on reference correctness.
Texts keep their positions; A/B labels and candidate letters are exchanged.
Same text position therefore means the same answer meaning within each pair.
This tests sensitivity to label assignment; it does not prove an internal mechanism.
Original and relabelled calls are consecutive within shuffled, balanced pairs.
Historical 3% consecutive and 5-6% between-run differences are descriptive context, not a matched noise subtraction.
Timing covers verifier calls only. Conditions are paired, not independent.
