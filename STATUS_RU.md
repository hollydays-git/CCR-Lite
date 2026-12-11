# CCR-Lite project status as of 3 December 2026

The main project directory, `ccr-lite`, contains the code, application, reports and experiment archives. The [README](README.md) explains how to run the demo and reproduce the results. New files under `results/` enter Git after review. The held-out set and full source CSV remain local.

- **26 November.** The five-way Qwen comparison was completed. The two-check rule scored 210/300 against a baseline of 196/300. P(True) scored 204/300. [Report 005](reports/Progress_Report_005_EXP006.pdf)
- **2 December.** On Llama, the two-check rule scored 210/300 against a baseline of 181/300. It repaired 43 errors and damaged 14 correct answers. [Report 006](reports/Progress_Report_006_Llama_Transfer.pdf)
- At this date, T3.1 next called for a third model. Independent evaluation on 490 questions requires a separate protocol.

## Status as of 22 November 2026

| Item | Status and evidence |
|---|---|
| T1.1 | All 100 pairs had identical question text, A/B assignments and messages. Baseline answers differed for items 9, 11, 37, 53 and 75. Inference settings, kernel and memory placement changed together, so the archives cannot isolate a single cause. |
| T1.2 | The configuration explicitly sets `num_gpu=99` and checks full VRAM residency and a context length of 4096. Repeating 100 requests produced different answers on items 11 and 37. Instructions for holding system updates are ready for the machine owner. |
| T1.3 | Only root can read the CPU energy counter. Commands to manage access and a five-minute collector sampling at ≥1 Hz are ready. System configuration, the CPU+GPU pilot and measurements in joules await the owner. |
| T1.4 | On 300 questions, EXP-005 repaired 23 errors and damaged 8 correct answers, gaining 5.00 percentage points with 74.2% change precision. A historical reanalysis of 100 questions under a different rule gave 8 repairs, 2 damages, +6.00 points and 80.0% precision. |
| T1.5 | The local repository for hollydays-git/CCR-Lite has the report-003 and report-004 tags, checks and instructions. Publication requires the owner to sign in. The supervisor’s username for the invitation is unknown. |
| T2.1–T2.2 | The protocol preceded reanalysis and collection. The 300 original candidates received 1,200 verifier calls, plus one separate warm-up. Of four configurations, the legacy instruction with two agreeing checks scored highest at 210/300 (+4.67 points). The neutral two-check rule scored 195/300 (−0.33 points). |
| T2.3 | Both uncertainty signals were measured. Original/swapped (O/S) disagreement triggered on 51/300 questions. Both policies scored 200/300. The rate-matched control randomly selected 51 questions. |
| T2.4 | P(True) was technically available for 40/40 answer options on 20 questions. The author left the amendment for 560 further calls and one warm-up pending approval. |
| T2.5 | A one-page memo recorded a GO decision among four configurations. The legacy two-check configuration and its checksums were frozen. Selection including the fifth configuration remained open. |
| T3.1–T3.3 | Transfer to Llama 3.2 3B and a third family, the Qwen 1.5B → 3B cascade and idle-subtracted energy blocks await final selection and measurement readiness. Gemma 2 2B is the default third model among the permitted options. |
| T3.4 | Two separate blinded forms and the κ calculation are ready for 12 flagged questions. Two independent raters are needed. |
| T3.5–T3.6 | The EXP-010 protocol and its tag are pending. The final 490-question file remained unopened throughout this work. |
| Demo | A standalone page covers 300 questions, a screen recording lasts 2:06, and the Streamlit app supports live and archived answers. The archive, calculations and model calls were checked. An interrupted dependency download prevented verification of Streamlit startup. The supervisor will conduct the 30-minute fresh-machine check and review the demo at the meeting. |

The decision at this date is recorded in [the EXP-006 development memo](reports/EXP-006_Development_Decision.pdf). Read plans predating 22 November in light of this assignment. GO requires both a gain of at least 3 percentage points on 300 questions and change precision strictly above 60%. Independent evaluation requires a separate protocol after the decision on the fifth configuration.
