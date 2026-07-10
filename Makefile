PYTHON ?= python3
VENV := .venv
BIN := $(VENV)/bin

.PHONY: setup preflight run test run-local-api run-local-ui run-comfy run-local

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

# --- Local 0đ Video Creator & ComfyUI Launchers ---

run-local-api:
	@echo "🚀 Khởi động FastAPI Backend (Port 8000)..."
	cd main-video-local && ../.venv/bin/uvicorn web.api:app --host 127.0.0.1 --port 8000

run-comfy:
	@echo "🚀 Khởi động ComfyUI (Port 8188)..."
	cd model/ComfyUI && ../../.venv/bin/python3 main.py --listen 127.0.0.1

run-local:
	@echo "🔥 Đang khởi động đồng thời ComfyUI (8188) và FastAPI Backend (8000)..."
	@echo "👉 Nhấn Ctrl+C để tắt cả hai ứng dụng."
	@bash -c "trap 'kill 0' SIGINT; \
	(cd model/ComfyUI && ../../.venv/bin/python3 main.py --listen 127.0.0.1) & \
	(cd main-video-local && ../.venv/bin/uvicorn web.api:app --host 127.0.0.1 --port 8000) & \
	wait"
