# Development protocol v1: hardware amendment

Recorded before collection on 15 November 2026.

The original dev_v1_001 baseline is retained as an exploratory historical run. Its environment note contains an unfilled placeholder; unrecorded conditions cannot be reconstructed. Its completion metadata reports zero VRAM allocation.

The current preflight detects NVIDIA GeForce GTX 1650 Ti (4096 MiB), driver 595.99.02, mains power and performance mode. GPU availability changes the runtime fingerprint. Start a new baseline dev_v1_002 and use only its frozen candidates for EXP-004 and EXP-005. Actual model placement must be checked from completion metadata; availability alone does not establish GPU inference.

Model, Ollama version, prompts, options, development questions, schedules, validation and analysis rules remain those of protocol v1. The original protocol and runner are unchanged. The reason for this new series is hardware configuration, not accuracy selection. Do not pool timings from the two series as a method comparison. The held-out set remains unused.

Background processes are captured automatically. Their absence and the service environment are not asserted. Energy is not measured by these runs; available GPU power telemetry is not an integrated energy measurement. CPU energy counters remain inaccessible in the preflight.
