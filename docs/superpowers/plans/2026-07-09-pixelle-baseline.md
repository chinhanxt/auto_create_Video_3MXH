# Pixelle Baseline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Khởi động Pixelle Video gốc và xác minh renderer local mà không sửa source hoặc gọi API trả phí.

**Architecture:** Mọi script, virtualenv, config runtime, log và artifact nằm ngoài `main-video/`. Một harness nhỏ tạo checksum, chạy preflight và smoke-test trực tiếp các service Playwright/FFmpeg bằng fixture local.

**Tech Stack:** Python 3.12, Streamlit, Playwright Chromium, FFmpeg/ffprobe, pytest.

---

### Task 1: Read-only checksum and preflight

**Files:**
- Create: `tools/pixelle_baseline/preflight.py`
- Create: `tests/test_pixelle_preflight.py`
- Create: `artifacts/pixelle-baseline/.gitkeep`

- [ ] **Step 1: Write the failing checksum test**

```python
from pathlib import Path
from tools.pixelle_baseline.preflight import source_checksum

def test_checksum_ignores_runtime_files(tmp_path):
    (tmp_path / "source.py").write_text("x", encoding="utf-8")
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__/x.pyc").write_bytes(b"cache")
    first = source_checksum(tmp_path)
    (tmp_path / "__pycache__/x.pyc").write_bytes(b"changed")
    assert source_checksum(tmp_path) == first
```

- [ ] **Step 2: Verify RED**

Run: `.venv/bin/python -m pytest tests/test_pixelle_preflight.py -q`

Expected: FAIL because `tools.pixelle_baseline.preflight` does not exist.

- [ ] **Step 3: Implement preflight**

Implement deterministic SHA-256 over source files while excluding `.git`, `.venv`, `__pycache__`, output, logs, secrets and generated artifacts. Report Python, FFmpeg, ffprobe, fontconfig, Chromium and disk space as JSON without reading `.env`.

- [ ] **Step 4: Verify GREEN**

Run: `.venv/bin/python -m pytest tests/test_pixelle_preflight.py -q`

Expected: PASS.

### Task 2: Install isolated upstream runtime and launch Streamlit

**Files:**
- Create: `tools/pixelle_baseline/setup.sh`
- Create: `tools/pixelle_baseline/run_streamlit.sh`
- Create: `artifacts/pixelle-baseline/config.yaml`

- [ ] **Step 1: Save checksum before setup**

Run:

```bash
.venv/bin/python -m tools.pixelle_baseline.preflight \
  --source main-video \
  --output artifacts/pixelle-baseline/preflight-before.json
```

Expected: JSON contains a non-empty source checksum and no secret values.

- [ ] **Step 2: Create isolated environment**

`setup.sh` creates `.pixelle-venv`, installs `main-video` editable without modifying it, then runs `.pixelle-venv/bin/playwright install chromium`.

- [ ] **Step 3: Create local-only runtime config**

Write config under `artifacts/pixelle-baseline/config.yaml`, with empty cloud credentials and self-host URLs only. Never place it in `main-video/`.

- [ ] **Step 4: Start Streamlit**

Run:

```bash
tools/pixelle_baseline/run_streamlit.sh
```

Expected: Streamlit responds on `http://127.0.0.1:8501` and logs to `artifacts/pixelle-baseline/streamlit.log`.

### Task 3: Playwright and FFmpeg smoke test

**Files:**
- Create: `tools/pixelle_baseline/smoke.py`
- Create: `tests/test_pixelle_smoke.py`

- [ ] **Step 1: Write failing smoke helper test**

Test fixture generation creates a valid PNG and mono WAV without touching `main-video/`.

- [ ] **Step 2: Verify RED**

Run: `.venv/bin/python -m pytest tests/test_pixelle_smoke.py -q`

Expected: FAIL because smoke helpers do not exist.

- [ ] **Step 3: Implement smoke harness**

Generate local fixtures, import `HTMLFrameGenerator` and `VideoService` from upstream through `PYTHONPATH`, render a template to PNG, create MP4 from PNG + WAV, and save ffprobe JSON under `artifacts/pixelle-baseline/`.

- [ ] **Step 4: Run real smoke test**

Run:

```bash
.pixelle-venv/bin/python -m tools.pixelle_baseline.smoke
```

Expected: `rendered-frame.png`, `rendered-video.mp4`, and `ffprobe.json` exist.

- [ ] **Step 5: Verify source remains unchanged**

Run preflight again and compare before/after checksums.

Expected: checksums match exactly.

- [ ] **Step 6: Commit harness only**

Stage `tools/pixelle_baseline`, tests, plan and `.gitkeep`; do not stage `main-video/`, `.pixelle-venv`, config, logs, media, `.env` or key files.
