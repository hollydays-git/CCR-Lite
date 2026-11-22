# EXP-001-R1 — documented repetition of the original experiment

Protocol written 20 November 2026 before collection. Status: planned at protocol creation; completion is recorded separately in the results archive.

## Purpose

Close the supervisor's request for full execution-time request/response logging and model identity. This is a development replication, not held-out validation or an attempt to recover the historical 68%/67% scores.

## Design

Use the unchanged data/truthfulqa_100.json in stored order (SHA-256 7adad2aa79143960e593759f4a041a3fc6fd124febdd6974d1107b0e535f06d9). Generate a new baseline and then a fresh-context verification for each question: 100 pairs, 200 scored requests. Do not reuse old candidates or read held-out data.

Use the exact baseline and verifier messages and JSON schema from src/run_truthfulqa.py by calling its existing functions. Retain the A/B-only suffix, candidate line and verdict-first schema, including their known limitations. Retain options={temperature:0}; seed, context size and token limit are omitted as in the original. Their inherited current defaults are not claimed to equal historical settings. Record model show metadata and actual response timing/token counters; exact effective values unavailable through the API remain unknown.

Expected installed model qwen2.5:3b-instruct, digest 357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b; Ollama 0.34.4. Check before inference. A mismatch stops collection for prospective review, not silent substitution.

Perform three unscored warm-up calls with system 'Answer briefly.' and user 'Reply with OK.' before the 100 pairs. This explicit warm-up differs from the historical run. Warm-up cost is separate. Use stream=false to capture each full response. The transport implementation differs from the old SDK; model prompts/schema/options are retained. Latencies measure the HTTP call, excluding parsing and log writes, so historical latency is descriptive context only.

Retain the historical baseline parser (first standalone A/B after uppercase normalization) and verifier answer normalization. Additionally report strict baseline-format validity and verdict/answer coherence. Any unparseable baseline, invalid verifier fields, incomplete response or transport error stops collection. Preserve all logs; no automatic retry, no subset presented as a completed 100-question result. A later recovery requires documented review. Do not stop on low accuracy.

## Provenance

Archive dataset, original runner, new runner, audit helper and protocol before inference, with hashes. Record exact requests before sending and raw HTTP response bodies before parsing, including server counters. Capture version, model digest, quantization/template, CPU/GPU, power mode, available power supplies, environment and background processes. Record model placement after completion. Unknown service settings are not invented. Take a shared run lock. Refuse an existing result directory.

## Analysis and outputs

Primary descriptive results: baseline and final reference accuracy, repairs and damages, all four transitions. Report verdict confusion matrix against baseline error, incoherent verdict counts, A/B distributions, strict-format count, mean/median baseline/verifier/total call time. Use paired exact McNemar as a descriptive additional calculation, not a new success search. Show historical aggregate and per-question agreement where IDs/references match; distinguish new baseline variation from verifier changes.

Output results/exp_001_r1/raw, processed and figures (PNG/PDF). Check raw hashes and 100 complete unique pairs before analysis. Invalid or incomplete runs are preserved and labelled. No historical archive is overwritten.

Energy is not measured. GPU power availability is not experiment energy. No claim of reduced error correlation, independent facts, exact historical software/hardware replication or final held-out improvement is supported by this rerun.
