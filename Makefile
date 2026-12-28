PYTHON ?= $(shell for p in python3 python3.14 python3.13 python3.12 python3.11; do $$p -c 'import sys; assert sys.version_info >= (3,11)' 2>/dev/null && echo $$p && break; done)
PY = .venv/bin/python
VERSION ?= v0_rules
SPLIT ?= challenge
.PHONY: run setup test lint eval report check
setup:
	@test -n "$(PYTHON)" || (echo "Install Python 3.11+" && exit 1)
	$(PYTHON) -m venv .venv
	$(PY) -m pip install -r requirements.txt
	$(PY) scripts/web_assets.py
run:
	$(PY) -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
test:
	$(PY) -m pytest -q
lint:
	.venv/bin/ruff check .
	$(PY) scripts/check_repo_hygiene.py
eval:
	$(PY) -m evals.run_eval --version $(VERSION) --split $(SPLIT)
report:
	$(PY) -m evals.report
check: lint test
