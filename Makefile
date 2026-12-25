VENV := .venv
PY := $(VENV)/bin/python

.PHONY: setup test lint typecheck stage4 figures

setup:
	python3.12 -m venv $(VENV)
	$(VENV)/bin/pip install -e ".[dev]"

test:
	$(PY) -m pytest

lint:
	$(VENV)/bin/ruff check .
	$(VENV)/bin/ruff format --check .

typecheck:
	$(VENV)/bin/mypy src

stage4:
	$(PY) -m llm_judge_reliability.summarize --items results/items/v1/public_items.jsonl --truth results/items/v1/sealed_truth.jsonl --campaign-dir results/campaign/v1 --out-json results/campaign/v1/stage4/mismatch_check.json --out-report results/campaign/v1/stage4/MISMATCH_CHECK.md
	$(PY) -m llm_judge_reliability.deterministic_cost --out-json results/campaign/v1/stage4/deterministic_cost.json --out-report results/campaign/v1/stage4/DETERMINISTIC_COST.md

figures:
	$(PY) figures/build_data.py
	for f in figures/fig*.py; do $(PY) $$f; done
