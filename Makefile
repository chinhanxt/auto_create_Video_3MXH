PYTHON ?= python3
VENV := .venv
BIN := $(VENV)/bin

.PHONY: setup preflight run test

setup:
	$(PYTHON) -m venv $(VENV)
	$(BIN)/python -m pip install -U pip
	$(BIN)/python -m pip install -e ".[dev]"
	$(BIN)/python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
	$(BIN)/python -m pip install -e model/Kokoro

preflight:
	$(BIN)/python -m auto_video_creator.cli preflight

run:
	$(BIN)/python -m auto_video_creator.cli serve

test:
	$(BIN)/python -m pytest -q
