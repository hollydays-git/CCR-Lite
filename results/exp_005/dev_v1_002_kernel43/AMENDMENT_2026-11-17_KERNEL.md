# EXP-005 kernel amendment, 17 November 2026

Status: prospective; recorded before any EXP-005 model calls. The user agreed to document the kernel update rather than reboot into the previous kernel. BASE-DEV-v1 and EXP-004 dev_v1_002 outcomes have already been inspected. No EXP-005 or held-out outcomes informed this amendment.

## Scope and rationale

The completed baseline and EXP-004 dev_v1_002 recorded `Linux-7.0.0-42-generic-x86_64-with-glibc2.39`. The preflight supplied on 17 November records `Linux-7.0.0-43-generic-x86_64-with-glibc2.39`. Model digest, Ollama version, GPU identity/driver, CPU identity, power mode, Python and installed Python dependencies match the earlier series. Full compatibility must still be checked immediately before collection.

Authorize only this exact platform-string transition for a new EXP-005 run named `dev_v1_002_kernel43`. Require every other runtime-fingerprint field to match both archived prerequisites exactly. This is a documented change in runtime, not a claim that the kernels are equivalent. Subsequent kernel, driver, dependency, model, prompt or configuration changes are not authorized by this amendment.

## Collection and provenance

- Keep the original protocol, schedules, `run_development_v1.py`, and all completed archives unchanged.
- Use `run_exp005_kernel43.py`, which imports the frozen v1 request construction, response validation, collection and recovery functions. Record and seal both the original helper and the new entrypoint source snapshots, plus this amendment.
- Pin the baseline and EXP-004 dev_v1_002 seal and completion hashes. Use exactly their 300 frozen baseline candidates; do not regenerate any baseline or EXP-004 answers.
- Collect the four conditions O, S, C1 and C2 contemporaneously on kernel 43, using the original balanced schedule, prompts, schemas and options. The budget remains 1200 scored calls plus three warm-ups, with only the original explicit transport recovery allowance.
- Preserve actual kernel-43 metadata. Never normalize the recorded platform to kernel 42. Resumption requires exact agreement with the new run's full runtime fingerprint, source, amendment, dependencies and environment note.
- Use mains power and performance mode; avoid competing model workloads and document background activity. Available GPU hardware does not prove inference placement; record placement at completion. Energy remains `energy_not_measured`.
- Do not read `held_out.json`. No additional pilot calls, outcome-based stopping, prompt selection or repeated successful calls are authorized.

## Analysis and interpretation

Retain all original metrics, denominators, invalid-output rules, strata and grouped-bootstrap settings. The primary label and position contrasts compare conditions collected within the new EXP-005 run. Accuracy, repairs and damages remain conditional on the frozen kernel-42 baseline candidates; this is not a new end-to-end baseline comparison.

Retain the secondary EXP-005 O versus EXP-004 L+ comparison, with identical request bodies and candidates. Label it explicitly as an across-kernel descriptive comparison. Differences may reflect session/runtime changes; they cannot isolate the effect of the kernel, establish same-runtime repeatability, or provide a noise correction for the layout contrasts. In particular, do not interpret cross-stage timing differences as isolated method effects or energy savings.

The analyzer must verify this exact amendment and archived prerequisites before accepting the otherwise incompatible fingerprints. Include the runtime transition and these interpretation limits in both the machine-readable summary and the readable report. Ordinary unamended runs retain strict runtime equality checks.

## Readiness and stopping

Before collection, pass offline tests showing that only the exact platform transition is accepted, other runtime changes are rejected, all 1203 request bodies match the v1 plan, archives and resume protections work, and the amended analysis preserves its caveat. A preflight must then check the live runtime against both prerequisites without inference. The original failure and completion rules remain in force.
