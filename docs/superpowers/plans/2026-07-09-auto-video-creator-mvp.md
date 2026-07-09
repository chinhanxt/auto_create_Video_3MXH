# Auto Video Creator MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Xây dựng ứng dụng Gradio local tạo một video tiếng Việt từ kịch bản, dùng Gemini hoặc ảnh local, Kokoro TTS, faster-whisper, MoviePy/FFmpeg và tùy chọn upload YouTube.

**Architecture:** Package Python `auto_video_creator` chứa các adapter độc lập và một orchestrator lưu artifact theo job. Gradio chỉ chuyển dữ liệu vào pipeline và hiển thị kết quả; các SDK bên ngoài được import lười để test không cần model, GPU, API hoặc quota.

**Tech Stack:** Python 3.12, Gradio, Kokoro Vietnamese, google-genai, faster-whisper, MoviePy 2, FFmpeg/ffprobe, Google YouTube Data API v3, pytest.

---

## File map

- `pyproject.toml`: package metadata, runtime dependencies, pytest config và CLI.
- `.env.example`, `.gitignore`: mẫu cấu hình và bảo vệ secret/artifact.
- `src/auto_video_creator/config.py`: cấu hình từ environment.
- `src/auto_video_creator/models.py`: request, artifact và output profile.
- `src/auto_video_creator/images.py`: Gemini provider, local provider và fallback.
- `src/auto_video_creator/tts.py`: adapter Kokoro.
- `src/auto_video_creator/subtitles.py`: faster-whisper và SRT.
- `src/auto_video_creator/render.py`: timeline và render MoviePy/FFmpeg.
- `src/auto_video_creator/youtube.py`: OAuth, metadata, scheduling và upload.
- `src/auto_video_creator/pipeline.py`: job orchestration, manifest và lỗi theo stage.
- `src/auto_video_creator/app.py`: Gradio UI.
- `src/auto_video_creator/cli.py`: preflight và launch.
- `tests/`: unit/integration tests không gọi dịch vụ thật.
- `assets/images/.gitkeep`, `outputs/.gitkeep`: thư mục mặc định.
- `Makefile`, `README.md`: lệnh setup/run/test và hướng dẫn.

### Task 1: Project foundation and safe configuration

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `.gitignore`
- Create: `src/auto_video_creator/__init__.py`
- Create: `src/auto_video_creator/config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: Write the failing configuration tests**

```python
from auto_video_creator.config import Settings

def test_settings_use_safe_defaults(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    settings = Settings.from_env(root=tmp_path)
    assert settings.output_dir == tmp_path / "outputs"
    assert settings.gemini_api_key is None

def test_public_dict_redacts_secrets(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "secret-value")
    settings = Settings.from_env(root=tmp_path)
    assert "secret-value" not in str(settings.public_dict())
```

- [ ] **Step 2: Run tests and verify RED**

Run: `python3 -m pytest tests/test_config.py -q`

Expected: FAIL because `auto_video_creator.config` does not exist.

- [ ] **Step 3: Add package metadata and minimal settings implementation**

Implement a frozen `Settings` dataclass with `from_env(root=None)`, paths for assets/outputs/YouTube credentials, Gemini and Whisper settings, and `public_dict()` returning only safe status values. Add dependencies and pytest `pythonpath = ["src"]` to `pyproject.toml`.

- [ ] **Step 4: Protect secrets**

Add `.env`, `model/AI_gemini/key*`, `client_secret*.json`, `token*.json`, `.venv/`, caches and generated output contents to `.gitignore`. Add variable names without real values to `.env.example`.

- [ ] **Step 5: Run tests and verify GREEN**

Run: `python3 -m pytest tests/test_config.py -q`

Expected: `2 passed`.

### Task 2: Request models and validation

**Files:**
- Create: `src/auto_video_creator/models.py`
- Create: `tests/test_models.py`

- [ ] **Step 1: Write failing tests**

```python
import pytest
from auto_video_creator.models import VideoRequest, VideoProfile

def test_profile_dimensions():
    assert VideoProfile.LANDSCAPE.size == (1920, 1080)
    assert VideoProfile.PORTRAIT.size == (1080, 1920)

def test_request_rejects_blank_script():
    with pytest.raises(ValueError, match="kịch bản"):
        VideoRequest(script=" ", image_prompt="", title="Video")

def test_request_normalizes_tags():
    request = VideoRequest(script="Xin chào.", image_prompt="phong cảnh", title="A", tags="a, b, a")
    assert request.tag_list == ["a", "b"]
```

- [ ] **Step 2: Verify RED**

Run: `python3 -m pytest tests/test_models.py -q`

Expected: FAIL because models are missing.

- [ ] **Step 3: Implement models**

Create `VideoProfile` enum, validated `VideoRequest`, `JobArtifacts` and `PipelineResult`. Keep serialization JSON-safe and exclude credentials by construction.

- [ ] **Step 4: Verify GREEN**

Run: `python3 -m pytest tests/test_models.py -q`

Expected: `3 passed`.

### Task 3: Image providers with fallback

**Files:**
- Create: `src/auto_video_creator/images.py`
- Create: `tests/test_images.py`
- Create: `assets/images/.gitkeep`

- [ ] **Step 1: Write failing fallback tests**

```python
from pathlib import Path
from PIL import Image
from auto_video_creator.images import AutoImageProvider, LocalImageProvider

class BrokenProvider:
    def generate(self, prompt, count, output_dir, profile):
        raise RuntimeError("quota")

def test_auto_provider_falls_back_to_local(tmp_path):
    assets = tmp_path / "assets"
    assets.mkdir()
    Image.new("RGB", (32, 32), "blue").save(assets / "one.png")
    provider = AutoImageProvider(BrokenProvider(), LocalImageProvider(assets))
    result = provider.generate("scene", 1, tmp_path / "out", "16:9")
    assert result.source == "local"
    assert result.paths[0].exists()
```

- [ ] **Step 2: Verify RED**

Run: `python3 -m pytest tests/test_images.py -q`

Expected: FAIL because providers are missing.

- [ ] **Step 3: Implement providers**

Define `ImageBatch`, `ImageProvider` protocol, `LocalImageProvider`, lazy `GeminiImageProvider` using `google.genai`, and `AutoImageProvider`. Validate image bytes with Pillow, copy assets into the job, and only fallback in auto mode.

- [ ] **Step 4: Verify GREEN**

Run: `python3 -m pytest tests/test_images.py -q`

Expected: PASS.

### Task 4: Kokoro TTS adapter

**Files:**
- Create: `src/auto_video_creator/tts.py`
- Create: `tests/test_tts.py`

- [ ] **Step 1: Write failing adapter test**

```python
import numpy as np
from auto_video_creator.tts import KokoroTTS

class FakeEngine:
    def synthesize(self, text, speed):
        return np.zeros(2400, dtype=np.float32), "phonemes"

def test_tts_writes_24khz_wav(tmp_path):
    output = tmp_path / "voice.wav"
    KokoroTTS(engine=FakeEngine()).synthesize("Xin chào", output, voice="diem_trinh", speed=1.0)
    import soundfile as sf
    _, rate = sf.read(output)
    assert rate == 24000
```

- [ ] **Step 2: Verify RED**

Run: `python3 -m pytest tests/test_tts.py -q`

Expected: FAIL because adapter is missing.

- [ ] **Step 3: Implement lazy Kokoro adapter**

Load `KokoroVietnamese` only on first real call, cache engines by voice, write WAV through soundfile, reject empty audio, and accept an injected engine for tests.

- [ ] **Step 4: Verify GREEN**

Run: `python3 -m pytest tests/test_tts.py -q`

Expected: PASS.

### Task 5: faster-whisper subtitles

**Files:**
- Create: `src/auto_video_creator/subtitles.py`
- Create: `tests/test_subtitles.py`

- [ ] **Step 1: Write failing SRT tests**

```python
from auto_video_creator.subtitles import Segment, write_srt

def test_write_srt_formats_timestamp_and_skips_blank(tmp_path):
    path = tmp_path / "a.srt"
    write_srt([Segment(0.0, 1.25, " Xin chào "), Segment(1.25, 2, " ")], path)
    text = path.read_text(encoding="utf-8")
    assert "00:00:00,000 --> 00:00:01,250" in text
    assert "Xin chào" in text
    assert text.count("-->") == 1
```

- [ ] **Step 2: Verify RED**

Run: `python3 -m pytest tests/test_subtitles.py -q`

Expected: FAIL because subtitle module is missing.

- [ ] **Step 3: Implement subtitle adapter**

Add immutable `Segment`, SRT timestamp serialization, `write_srt`, and lazy `FasterWhisperTranscriber` configured for Vietnamese. Convert model segments into local objects before writing.

- [ ] **Step 4: Verify GREEN**

Run: `python3 -m pytest tests/test_subtitles.py -q`

Expected: PASS.

### Task 6: Timeline and video rendering

**Files:**
- Create: `src/auto_video_creator/render.py`
- Create: `tests/test_render.py`

- [ ] **Step 1: Write failing timeline test**

```python
from auto_video_creator.render import allocate_durations

def test_allocate_durations_cover_audio():
    values = allocate_durations(10.0, 3)
    assert len(values) == 3
    assert abs(sum(values) - 10.0) < 0.001
    assert all(value > 0 for value in values)
```

- [ ] **Step 2: Verify RED**

Run: `python3 -m pytest tests/test_render.py::test_allocate_durations_cover_audio -q`

Expected: FAIL because renderer is missing.

- [ ] **Step 3: Implement timeline and renderer**

Implement deterministic duration allocation and `MoviePyRenderer.render(images, audio, subtitles, output, profile)`. Use MoviePy 2 APIs for cover resize/crop, gentle zoom, concatenation and audio; use FFmpeg subtitle filter for final burn and H.264/AAC output. Invoke subprocess with argument arrays, never shell strings.

- [ ] **Step 4: Add real integration test**

Generate a 64x64 image and one-second WAV fixture at test runtime, render a low-resolution test profile, then use `ffprobe` JSON output to assert one video stream, one audio stream and expected dimensions. Skip only when FFmpeg is not installed.

- [ ] **Step 5: Verify GREEN**

Run: `python3 -m pytest tests/test_render.py -q`

Expected: all render tests pass.

### Task 7: YouTube validation and upload adapter

**Files:**
- Create: `src/auto_video_creator/youtube.py`
- Create: `tests/test_youtube.py`

- [ ] **Step 1: Write failing validation tests**

```python
import pytest
from auto_video_creator.youtube import build_video_body

def test_scheduled_video_must_be_private():
    with pytest.raises(ValueError, match="private"):
        build_video_body("A", "B", [], "public", "2030-01-01T00:00:00Z")

def test_video_body_contains_metadata():
    body = build_video_body("A", "B", ["x"], "unlisted", None)
    assert body["snippet"]["tags"] == ["x"]
    assert body["status"]["privacyStatus"] == "unlisted"
```

- [ ] **Step 2: Verify RED**

Run: `python3 -m pytest tests/test_youtube.py -q`

Expected: FAIL because YouTube module is missing.

- [ ] **Step 3: Implement adapter**

Implement metadata validation, installed-app OAuth with local token cache, lazy Google imports, resumable upload, and a return value containing YouTube video ID/URL. Never include credentials in logs or exceptions returned to UI.

- [ ] **Step 4: Verify GREEN**

Run: `python3 -m pytest tests/test_youtube.py -q`

Expected: PASS without network access.

### Task 8: Pipeline orchestration and manifests

**Files:**
- Create: `src/auto_video_creator/pipeline.py`
- Create: `tests/test_pipeline.py`

- [ ] **Step 1: Write failing happy-path and failure-state tests**

Use fake image, TTS, subtitle and renderer adapters that create marker files. Assert stage order, expected artifact paths and `manifest.json`. Add a broken subtitle fake and assert the manifest reports `failed_stage == "subtitles"` while images and WAV remain.

- [ ] **Step 2: Verify RED**

Run: `python3 -m pytest tests/test_pipeline.py -q`

Expected: FAIL because pipeline is missing.

- [ ] **Step 3: Implement orchestrator**

Create collision-resistant UTC job IDs, one directory per job, atomic JSON writes, stage progress callbacks, structured `PipelineError`, sanitized request/manifest files, and independent upload status. Do not delete partial artifacts.

- [ ] **Step 4: Verify GREEN**

Run: `python3 -m pytest tests/test_pipeline.py -q`

Expected: PASS.

### Task 9: Gradio application

**Files:**
- Create: `src/auto_video_creator/app.py`
- Create: `tests/test_app.py`

- [ ] **Step 1: Write failing UI construction test**

```python
from auto_video_creator.app import build_app

def test_build_app_without_loading_models():
    app = build_app(pipeline_factory=lambda: None)
    assert app is not None
```

- [ ] **Step 2: Verify RED**

Run: `python3 -m pytest tests/test_app.py -q`

Expected: FAIL because app module is missing.

- [ ] **Step 3: Implement UI**

Build Gradio Blocks with script, prompt, metadata, voice, speed, image source, profile and Whisper controls. Wire render progress to audio/video/SRT outputs. Keep YouTube upload as a separate button enabled only after render and require confirmation checkbox.

- [ ] **Step 4: Verify GREEN**

Run: `python3 -m pytest tests/test_app.py -q`

Expected: PASS without model loading.

### Task 10: Setup, CLI, documentation and final verification

**Files:**
- Create: `src/auto_video_creator/cli.py`
- Create: `README.md`
- Modify: `Makefile`
- Create: `outputs/.gitkeep`
- Create: `tests/test_cli.py`

- [ ] **Step 1: Write failing preflight test**

Test that preflight reports Python, FFmpeg, assets, Gemini configuration and YouTube configuration as structured statuses without exposing secret values.

- [ ] **Step 2: Verify RED**

Run: `python3 -m pytest tests/test_cli.py -q`

Expected: FAIL because CLI is missing.

- [ ] **Step 3: Implement CLI and commands**

Add `auto-video preflight` and `auto-video serve --host 127.0.0.1 --port 7860`. Populate Make targets `setup`, `preflight`, `run` and `test`. Document `.env`, local image fallback, Kokoro model download, OAuth setup, artifact layout and troubleshooting.

- [ ] **Step 4: Verify focused and full tests**

Run:

```bash
python3 -m pytest -q
python3 -m auto_video_creator.cli preflight
```

Expected: all tests pass; preflight prints no secret values.

- [ ] **Step 5: Verify package and UI import**

Run:

```bash
python3 -m compileall -q src
python3 -c "from auto_video_creator.app import build_app; assert build_app()"
```

Expected: exit code 0.

- [ ] **Step 6: Manual smoke test**

Run `make run`, select local images, enter a short Vietnamese script, keep YouTube disabled, render 16:9 and confirm `voiceover.wav`, `subtitles.srt`, `video.mp4` and `manifest.json` exist in the same job directory. Repeat render with 9:16 and inspect output dimensions using ffprobe.
