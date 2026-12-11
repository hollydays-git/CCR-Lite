PYTHON ?= python3
export PYTHONPATH := $(CURDIR)/src
export MPLBACKEND := Agg
.PHONY: test smoke one demo reproduce-exp004 reproduce-exp005 reproduce-report004

test:
	$(PYTHON) -m unittest discover -s tests -q
smoke:
	$(PYTHON) analysis/smoke.py
one:
	$(PYTHON) analysis/smoke.py --one
demo:
	$(PYTHON) app/start.py
reproduce-exp004:
	$(PYTHON) analysis/reproduce.py exp004
reproduce-exp005:
	$(PYTHON) analysis/reproduce.py exp005
reproduce-report004:
	$(PYTHON) analysis/report004.py

.PHONY: reproduce-report003
reproduce-report003:
	$(PYTHON) analysis/figures003.py

.PHONY: reproduce-exp006 reproduce-llama
reproduce-exp006:
	$(PYTHON) analysis/compare_exp006_five.py . results/exp_006/ptrue_extension_20261126 reproduced/exp006
	cmp reproduced/exp006/comparison.json results/exp_006/five_arm_20261126/comparison.json
	cmp reproduced/exp006/per_question.csv results/exp_006/five_arm_20261126/per_question.csv

reproduce-llama:
	$(PYTHON) analysis/analyze_t3_1_llama.py . reproduced/llama
	cmp reproduced/llama/summary.json results/t3_1_llama/processed/summary.json
	cmp reproduced/llama/per_question.csv results/t3_1_llama/processed/per_question.csv

.PHONY: reproduce-gemma
reproduce-gemma:
	$(PYTHON) analysis/analyze_t3_1_llama.py . reproduced/gemma --family gemma
	cmp reproduced/gemma/summary.json results/t3_1_gemma/processed/summary.json
	cmp reproduced/gemma/per_question.csv results/t3_1_gemma/processed/per_question.csv
