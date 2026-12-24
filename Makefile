# The shortcut challenge.
#
#   make check        everything that needs no solver installed (this is what CI runs)
#   make solvers      build kissat, cadical, march_cu and lrat-trim into ./tools/bin
#   make verify DIR=submissions/x   check a submission
#   make help         the rest

SHELL   := /bin/bash
PYTHON  ?= python3
VENV    := .venv
PIP     := $(VENV)/bin/pip
PY      := $(VENV)/bin/python
BIN     := $(CURDIR)/tools/bin
export PATH := $(BIN):$(PATH)

.DEFAULT_GOAL := help

# ── the checks ───────────────────────────────────────────────────────────────

.PHONY: check
check: instances verifier site-data ## Everything that needs no solver installed
	@echo
	@echo "All checks passed."

.PHONY: instances
instances: ## Every instance matches its checksum and parses as DIMACS
	@echo "==> instances"
	@$(PYTHON) tools/check_instances.py

.PHONY: verifier
verifier: ## verify.py accepts good certificates and rejects bad ones
	@echo "==> the verifier"
	@$(PYTHON) tools/selftest_verify.py

.PHONY: shortcuts-test
shortcuts-test: $(VENV) ## The shortcuts still give the right answers (needs python-sat)
	@echo "==> the shortcuts"
	@$(PY) tools/selftest_shortcuts.py

.PHONY: site-data
site-data: ## The site's numbers still match results/
	@echo "==> the site data"
	@$(PYTHON) docs/build_data.py --check

.PHONY: verify
verify: ## Check a submission: make verify DIR=submissions/my-solver
	@test -n "$(DIR)" || { echo "usage: make verify DIR=submissions/my-solver"; exit 2; }
	@$(PYTHON) verify.py "$(DIR)"

# ── building things ──────────────────────────────────────────────────────────

$(VENV):
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --quiet --upgrade pip
	$(PIP) install --quiet -r requirements.txt

.PHONY: venv
venv: $(VENV) ## Python environment with python-sat and matplotlib

.PHONY: probsat
probsat: ## The reference local search
	cc -O2 -o $(BIN)/probsat shortcuts/probsat.c -lm
	@echo "built $(BIN)/probsat"

.PHONY: nonce
nonce: ## The plain SHA-256 enumeration loop
	cc -O3 -o $(BIN)/nonce_enumerate shortcuts/nonce_enumerate.c
	@echo "built $(BIN)/nonce_enumerate"

.PHONY: solvers
solvers: $(BIN) ## Build kissat, cadical, march_cu and lrat-trim into tools/bin
	@set -e; \
	tmp=$$(mktemp -d); trap 'rm -rf $$tmp' EXIT; \
	echo "==> kissat";    git clone -q --depth 1 https://github.com/arminbiere/kissat    $$tmp/kissat    && (cd $$tmp/kissat    && ./configure -q && make -s -j4) && cp $$tmp/kissat/build/kissat       $(BIN)/; \
	echo "==> cadical";   git clone -q --depth 1 https://github.com/arminbiere/cadical   $$tmp/cadical   && (cd $$tmp/cadical   && ./configure -q && make -s -j4) && cp $$tmp/cadical/build/cadical     $(BIN)/; \
	echo "==> lrat-trim"; git clone -q --depth 1 https://github.com/arminbiere/lrat-trim $$tmp/lrat-trim && (cd $$tmp/lrat-trim && ./configure   && make -s)      && cp $$tmp/lrat-trim/lrat-trim      $(BIN)/; \
	echo "==> march_cu";  git clone -q --depth 1 https://github.com/marijnheule/CnC      $$tmp/cnc      && (cd $$tmp/cnc/march_cu && make -s)                     && cp $$tmp/cnc/march_cu/march_cu    $(BIN)/ || echo "   march_cu did not build here; see results/TIER3-LOOKAHEAD.md"; \
	echo; ls -1 $(BIN)

$(BIN):
	@mkdir -p $(BIN)

# ── reproducing the measurements ─────────────────────────────────────────────

.PHONY: tier1
tier1: $(VENV) ## Rerun the Tier 1 benchmark (needs kissat)
	cd shortcuts && ../$(PY) bench.py 20
	cd shortcuts && ../$(PY) more.py 10

.PHONY: tier3
tier3: $(VENV) ## Regenerate the Tier 3 instances
	cd shortcuts && ../$(PY) tier3.py

.PHONY: tier3-baseline
tier3-baseline: ## Kissat on Tier 3, 300 s, four at a time (needs kissat)
	cd shortcuts && $(PYTHON) tier3_baseline.py 300 4

.PHONY: tier4
tier4: ## Regenerate Tier 4 and run the Kissat baseline (needs kissat)
	cd shortcuts && $(PYTHON) tier4.py && $(PYTHON) tier4_baseline.py 300 4

.PHONY: chart
chart: $(VENV) ## Redraw results/shortcut_chart.png
	cd shortcuts && ../$(PY) chart.py

.PHONY: data
data: ## Rebuild the site data from results/
	$(PYTHON) docs/build_data.py

.PHONY: serve
serve: data ## Preview the site at http://localhost:8000
	@echo "http://localhost:8000"
	@cd docs && $(PYTHON) -m http.server 8000

# ── housekeeping ─────────────────────────────────────────────────────────────

.PHONY: clean
clean: ## Remove build output, keeping the venv and the instances
	rm -rf shortcuts/cnf shortcuts/__pycache__ tools/__pycache__ $(BIN)

.PHONY: help
help:
	@echo "The shortcut challenge"
	@echo
	@grep -hE '^[a-zA-Z0-9_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
	  | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'
	@echo
	@echo "  Instances are committed, so you need none of this to take part:"
	@echo "  instances/tier1, instances/tier3, instances/tier4."
