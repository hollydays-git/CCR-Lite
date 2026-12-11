# CCR-Lite

Cross-Context Review Lite measures what happens when a small local language model checks its own answer to a binary factual question in a fresh context. It records helpful corrections, damage to initially correct answers, label sensitivity and cost. The supervised benchmark uses 300 development questions and a separately held set of 490. This repository and its demo distribute development questions only.

## Development results through 2 December 2026

| Model | Baseline | Two checks | Repairs | Damages | Gain |
|---|---:|---:|---:|---:|---:|
| Qwen 2.5 3B | 196/300 | 210/300 | 21 | 7 | +4.67 pp |
| Llama 3.2 3B | 181/300 | 210/300 | 43 | 14 | +9.67 pp |

The five-way Qwen comparison selected the legacy prompt with two checks. P(True) reached 204/300. Llama used the same rule on its own candidates. Its 24 invalid first replies counted as incorrect and skipped both checks. These are development results. The next transfer test is a third model.

[Report 005 · Qwen](reports/Progress_Report_005_EXP006.pdf) · [Report 006 · Llama](reports/Progress_Report_006_Llama_Transfer.pdf) · [Five-way decision](experiments/EXP-006/SELECTION_5_ARMS_2026-11-26.md) · [Transfer protocol](experiments/T3_1_LLAMA.md) · [Статус на русском](STATUS_RU.md)

## First run

Use Linux and Python 3.12. The report table reproduction and archived HTML replay need only the standard library. From the repository root:

```bash
make test
python3 analysis/archive_manifest.py
make reproduce-exp004 reproduce-exp005
make demo
```

Open http://127.0.0.1:8501. You can also open [the self-contained replay](app/offline/index.html) in a browser straight from the downloaded repository. Choose Qwen or Llama to inspect all 300 development questions for each model. The reproduction targets revalidate sealed raw responses, rebuild all 1,200 rows per experiment and check both tables and numeric summaries against their archived versions. Output goes into reproduced/. CI runs these checks offline on push and pull requests.

### Local model

Install Ollama 0.34.4 for experiment compatibility and start the service. Use Qwen2.5 3B Instruct, Q4_K_M, digest 357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b. The research GPU run used Linux 7.0.0-43-generic and NVIDIA 595.99.02. Local replay works on other hardware.

```bash
ollama pull qwen2.5:3b-instruct
make one
make smoke
```

The first target runs one development question. The smoke target runs five questions end to end through the same inference and decision functions used in the app. It validates responses and writes a separate demo_runs/smoke.jsonl. Allow time to download the model on a new machine. The core method and smoke target use Python's standard library and the loopback Ollama API.

### Interactive demo and presentation

To enter a custom binary question, compare live prompts or run a live batch, install the Streamlit dependencies in a separate environment:

```bash
python3 -m venv .venv-demo
.venv-demo/bin/python -m pip install -r requirements-demo.txt
make demo PYTHON=.venv-demo/bin/python
```

Select **Live Ollama** and inspect the exact request, raw response, parsed choice and latency. The five real calls produce a baseline and both prompt families in O and S. Archived replay uses the EXP-006 Qwen and T3.1 Llama calls. Both use the selected legacy O/S rule with verdict coherence. Under **Batch comparison**, the 300-question default gives Qwen 196 → 210 correct (21 repairs, 7 damages) and Llama 181 → 210 (43 repairs, 14 damages). All 24 invalid Llama baselines count as incorrect and have no verifier calls. Select **Label and position bias** to see how the two option texts map to the displayed letters. Rebuild the standalone page with `PYTHONPATH=src python3 app/export_replay.py`. Only development questions have a reference. A live model must be installed locally with Q4_K_M quantisation. Demo logs stay separate from experiment archives.

The [original walkthrough](app/media/offline-walkthrough.webm) and [screenshot](app/media/offline-replay.png) document the historical EXP-005 demo. The current replay offers model-specific examples of repairs, damage and prevented damage.

## Experiments and reports

[Thesis objectives](THESIS_OBJECTIVES.md) · [Research questions](THESIS_RESEARCH_QUESTIONS.md) · [Experiment roadmap](experiments/EXPERIMENT_ROADMAP_RU.md) · [Development protocol](experiments/development_protocol_v1/DEVELOPMENT_PROTOCOL_v1.md) · [Historical four-arm memo](reports/EXP-006_Development_Decision.pdf)

| Experiment | Reproduction or evidence |
|---|---|
| EXP-001 and EXP-001-R1 | Original CSV in results/exp_001/raw and replication logs in results/exp_001_r1/raw. Use make reproduce-report004 for the replication tables and four figures. |
| EXP-002 and EXP-002-C1 | See experiments/EXP-002.md, archived logs and processed summaries in results/exp_002 and results/exp_002_c1. Use src/analyze_exp002_gate.py --output with a new directory for the historical agreement replay. |
| EXP-003 | See experiments/EXP-003.md, the plan in results/exp_003/raw and its processed analysis. |
| EXP-004 and EXP-005 | make reproduce-exp004 and make reproduce-exp005. For the complete presentation tables and figures of Report 003 use make reproduce-report003. |
| EXP-006 | See experiments/EXP-006.md, configs/arms and results/exp_006. The commands below score the sealed run without inference. Never rerun the archived model calls to rebuild a table. |
| T3.1 | [Llama scores](results/t3_1_llama/processed/summary.json) and [per-question decisions](results/t3_1_llama/processed/per_question.csv). The run used Ollama 0.34.4, Llama 3.2 3B Instruct Q4_K_M, digest a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72. |

For figures or the EXP-006 bootstrap, use a separate Python environment with requirements-analysis.txt. requirements-research-lock.txt records the exact package set of the research environment.

```bash
python3 -m venv .venv-analysis
.venv-analysis/bin/python -m pip install -r requirements-analysis.txt
make reproduce-report003 reproduce-report004 PYTHON=.venv-analysis/bin/python
make reproduce-exp006 reproduce-llama PYTHON=.venv-analysis/bin/python
```

The last two targets write to reproduced/ and compare the regenerated tables and JSON with the archived results. They require no model calls. The repository tracks reviewed archives explicitly. New files under results/ stay local by default.

[Source and split metadata](data/truthfulqa_split_v1/metadata.json) record upstream TruthfulQA commit f6be04e52bbcb41d4d20daee6358231d4a5015d2 and file hashes. The full source and the final questions stay in the research vault. Because the split manifest lists the source rows for all 490 held-out questions in the public TruthfulQA dataset, the safeguard is procedural: the supervisor must approve the EXP-010 protocol and the team must tag it in Git as `exp010-freeze` before accessing those questions. [Held-out access procedure](experiments/held_out/README.md). The research archives preserve their original paths as provenance; the portable analysis resolves them within this clone.

## Git history and report tags

The report tags identify archived snapshots. They were added retrospectively, so their dates do not establish when the experiments ran. The early history includes a bulk import and commits attributed to a generic project account. Starting with R1, changes are committed under Daniil Istomin’s name as work progresses.

| Tag | Archived material |
|---|---|
| `report-003` | EXP-004 and EXP-005 |
| `report-004` | EXP-001 replication |
| `report-005` | Five-arm EXP-006 comparison on Qwen |
| `report-006` | Llama transfer report |
| `llama-run-001` | T3.1 run logs and per-question results in `results/t3_1_llama/` |

The Llama run and Report 006 entered Git in the same commit. The two tags point to that shared snapshot.

## Limits and AI assistance

Development selection is exploratory. Paired improvements here do not establish a held-out improvement, a causal effect of the GPU or energy savings. Two of 100 identical pinned baseline requests gave different answers across repeats. Transfer to the third family remains open. Energy, human ratings and the final evaluation remain pending. AI tools assisted with code, analysis, drafting and demo preparation. Scores are computed from retained model responses against the fixed binary references; human review and supervisory acceptance are distinct.

### Decision on selective verification (EXP-006)

On the 300 Qwen development questions, disagreement between the original and swapped layouts triggered verification on 51 items. Computing the signal took 600 extra model calls (two per item), and verifying the 51 candidates took another 102. This gave 200/300 correct for 702 calls above the shared baseline. Randomly choosing 51 items also gave 200/300 correct, for 102 extra calls. Running both verifier checks on every item gave 210/300 correct for 600 extra calls.

The first-token margin thresholds of 0, 0.25, 0.5 and 1.0 triggered checks on 0, 1, 3 and 5 items respectively. All four policies finished at the baseline score of 196/300. These development results close the selective-trigger investigation. The project will use the lazy O/S gate, which skips the swapped check whenever the first check already rules out a change. Archive replay reproduced the full gate’s final answers on Qwen, Llama and Gemma. The call counts above come from archived requests and replay. Energy savings remain unmeasured.

### Live lazy O/S gate

Run `PYTHONPATH=src python analysis/run_lazy.py` from the repository root with Ollama running.
Use `--model "Llama 3.2 3B"` to select Llama or `--id` to select a development question.
The JSON output lists the actual calls. An invalid baseline stops immediately. A valid baseline
triggers the original-layout check. The swapped-layout check runs only when the first check
coherently supports changing the answer. X and Y identify the first and second original options.
