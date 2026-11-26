# EXP-002 — Paired option-order diagnostic results

Validated 200 successful logged calls and 100 complete pairs against the
saved plan and raw response interpretations. Original available input hashes match.

- Semantic disagreement: 47/100 (47.0%).
- Same displayed B among disagreeing pairs: 46.
- Same displayed A among disagreeing pairs: 1.
- Verdict disagreement: 47/100.
- Accuracy against original references: original 66/100;
  swapped 71/100.
- Original correct -> swapped wrong: 21 pairs;
  original wrong -> swapped correct: 26 pairs.
- Original-condition answer differs from archived EXP-001: 3/100;
  verdict differs: 4/100.

Observed decisions are strongly sensitive to the tested representation, with a
marked tendency to retain displayed B in disagreeing pairs. This is descriptive
evidence under this configuration, not proof of a unique internal mechanism.
Historical original-condition differences also show imperfect reproducibility.
A within-session identical-prompt repeat control would help quantify instability
without position changes before attributing all paired differences to order.

The 100 candidate meanings are frozen from EXP-001. This is not a new end-to-end
pipeline benchmark or evidence that swapping universally improves performance.
Primary semantic disagreement does not depend on reference correctness. Accuracy
and transitions do depend on the original references, including disputed items.
Do not pool the conditions as 200 independent questions. Verifier-call timing
does not measure total pipeline latency, energy or carbon. No significance test
or generalization claim is supplied.

Full paired values are in paired_results.csv; disagreement_cases.csv isolates
the pairs for inspection. Raw logs remain unchanged.
