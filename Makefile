# ArmTune: one command to go from a fresh clone to a working setup.
#
#   make setup    check the Mac, install, build every baseline, run one end-to-end check
#   make test     the harness tests (about a minute)
#   make smoke    the end-to-end check alone: verify, prove and time a known-good candidate
#   make report   regenerate every chart and table from results/armtune.db
#   make demo     the Streamlit demo (installs streamlit on first use)
#   make dashboard   the hosted dashboard, in Docker on this Mac (http://localhost:8080)
#   make deploy      ship the dashboard and the latest results to Fly.io (see fly.toml)

PYTHON ?= python3
VENV   := .venv
BIN    := $(VENV)/bin

.PHONY: setup host install env baselines smoke test report prove demo dashboard deploy clean

setup: host install env baselines smoke
	@echo ""
	@echo "ArmTune is ready. Put an API key in .env, then try:  $(BIN)/armtune run popcount"

host:
	@test "$$(uname -s)" = Darwin || { echo "ArmTune needs macOS (got $$(uname -s))"; exit 1; }
	@test "$$(uname -m)" = arm64 || { echo "ArmTune needs an Apple Silicon Mac (got $$(uname -m))"; exit 1; }
	@xcrun --find clang >/dev/null 2>&1 || { echo "Apple clang not found: run  xcode-select --install"; exit 1; }
	@$(PYTHON) -c 'import sys; sys.exit(sys.version_info < (3, 11))' || { echo "Python 3.11+ needed ($(PYTHON))"; exit 1; }

$(BIN)/armtune: pyproject.toml
	$(PYTHON) -m venv $(VENV)
	$(BIN)/pip install --quiet --upgrade pip
	$(BIN)/pip install --quiet -e '.[dev,gemini]'
	@touch $@

install: $(BIN)/armtune

env:
	@test -f .env || { cp .env.example .env && echo "Created .env from .env.example: add the key(s) you use."; }

baselines: install
	$(BIN)/armtune bench --baseline

smoke: install
	$(BIN)/armtune bench popcount --candidate tests/fixtures/popcount_correct.s

test: install
	$(BIN)/pytest -q

report: install
	$(BIN)/armtune report

prove: install
	$(BIN)/armtune prove

demo: install
	@$(BIN)/python -c 'import streamlit' 2>/dev/null || $(BIN)/pip install --quiet -e '.[demo]'
	$(BIN)/streamlit run app/demo.py

dashboard:
	docker build -t armtune-dashboard .
	docker run --rm -p 8080:8080 -e ARMTUNE_DASHBOARD_OPEN=1 armtune-dashboard

deploy:
	@command -v fly >/dev/null || { echo "Install flyctl first: brew install flyctl, then: fly auth login"; exit 1; }
	fly deploy

clean:
	rm -rf results/build .pytest_cache
