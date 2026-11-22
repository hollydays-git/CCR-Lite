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
