# Local-Only Gemini and Kokoro Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace Pixelle cloud providers with one Streamlit pipeline using Gemini free quota, Kokoro Vietnamese, existing HTML templates, Playwright, and FFmpeg.

**Architecture:** New focused services live under `pixelle_video/local/` and are injected into a local pipeline. The upstream visual renderer and persistence code remain intact; cloud modules and UI tabs are removed only after local replacements pass tests.

**Tech Stack:** Python 3.12, Streamlit, google-genai, Kokoro Vietnamese, Pillow, Playwright Chromium, FFmpeg, pytest.

---

## File map

- `pixelle_video/local/config.py`: secret-safe environment configuration.
- `pixelle_video/local/models.py`: scene and job data models.
- `pixelle_video/local/gemini.py`: script and image generation.
- `pixelle_video/local/kokoro.py`: async-compatible Vietnamese TTS.
- `pixelle_video/local/pipeline.py`: scene rendering and MP4 assembly.
- `web/pipelines/local_create.py`: single local Streamlit workflow.
- `web/pipelines/__init__.py`: register only local workflow.
- `web/components/settings.py`: local Gemini/Kokoro status only.
- `tests/local/`: unit and integration protection.
- `pyproject.toml`: remove paid SDKs and add `google-genai`.

### Task 1: Protect the existing renderer

**Files:**
- Create: `tests/local/test_renderer_smoke.py`
- Create: `tests/local/conftest.py`

- [ ] **Step 1: Write a real renderer smoke test**

```python
@pytest.mark.asyncio
async def test_html_frame_and_ffmpeg_video(tmp_path, template_path, image_fixture, wav_fixture):
    frame = tmp_path / "frame.png"
    video = tmp_path / "video.mp4"
    generator = HTMLFrameGenerator(str(template_path))
    await generator.generate_frame("Tiêu đề", "Nội dung", str(image_fixture), output_path=str(frame))
    await generator.close_browser()
    VideoService().create_video_from_image(str(frame), str(wav_fixture), str(video), fps=12)
    assert frame.exists() and video.exists()
```

- [ ] **Step 2: Verify the test passes before refactoring**

Run: `.venv/bin/python -m pytest tests/local/test_renderer_smoke.py -q`

Expected: PASS with a real PNG and MP4.

- [ ] **Step 3: Commit**

Commit: `test: protect Pixelle renderer during local migration`.

### Task 2: Local configuration and models

**Files:**
- Create: `pixelle_video/local/__init__.py`
- Create: `pixelle_video/local/config.py`
- Create: `pixelle_video/local/models.py`
- Create: `tests/local/test_config.py`
- Create: `tests/local/test_models.py`

- [ ] **Step 1: Write failing key-fallback tests**

```python
def test_separate_keys_fall_back_to_common(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "common")
    settings = LocalSettings.from_env()
    assert settings.script_api_key == "common"
    assert settings.image_api_key == "common"
    assert "common" not in str(settings.public_status())
```

- [ ] **Step 2: Verify RED**

Run: `.venv/bin/python -m pytest tests/local/test_config.py tests/local/test_models.py -q`

Expected: FAIL because local modules do not exist.

- [ ] **Step 3: Implement**

```python
@dataclass(frozen=True)
class LocalSettings:
    script_api_key: str | None
    image_api_key: str | None
    script_model: str = "gemini-2.5-flash"
    image_model: str = "gemini-2.5-flash-image"

    @classmethod
    def from_env(cls):
        common = os.getenv("GEMINI_API_KEY")
        return cls(
            script_api_key=os.getenv("GEMINI_SCRIPT_API_KEY") or common,
            image_api_key=os.getenv("GEMINI_IMAGE_API_KEY") or common,
        )
```

Add validated `Scene`, `LocalVideoRequest`, and `LocalVideoResult` dataclasses.

- [ ] **Step 4: Verify GREEN and commit**

Run the two test files; expected PASS. Commit `feat: add secret-safe local configuration`.

### Task 3: Gemini script and image service

**Files:**
- Create: `pixelle_video/local/gemini.py`
- Create: `tests/local/test_gemini.py`

- [ ] **Step 1: Write failing fake-client tests**

```python
def test_generate_script_returns_scenes(fake_client):
    service = GeminiService(script_client=fake_client, image_client=fake_client)
    scenes = service.generate_script("Lòng biết ơn", scene_count=2)
    assert [scene.index for scene in scenes] == [1, 2]

def test_missing_key_keeps_manual_mode():
    with pytest.raises(GeminiUnavailable):
        GeminiService(None, None).generate_script("topic", 2)
```

- [ ] **Step 2: Verify RED**

Run: `.venv/bin/python -m pytest tests/local/test_gemini.py -q`

- [ ] **Step 3: Implement**

Use lazy `google.genai.Client`, request JSON scenes for script generation, validate/repair returned JSON, and save image bytes after Pillow verification. Convert quota/network exceptions to `GeminiUnavailable` without key values.

- [ ] **Step 4: Verify GREEN and commit**

Expected: tests pass without network. Commit `feat: add Gemini script and image generation`.

### Task 4: Kokoro Vietnamese service

**Files:**
- Create: `pixelle_video/local/kokoro.py`
- Create: `tests/local/test_kokoro.py`

- [ ] **Step 1: Write failing adapter test**

```python
def test_kokoro_writes_24khz_wav(tmp_path, fake_engine):
    output = tmp_path / "voice.wav"
    KokoroService(engine_factory=lambda voice: fake_engine).synthesize(
        "Xin chào", output, voice="diem_trinh", speed=1.0
    )
    _, sample_rate = soundfile.read(output)
    assert sample_rate == 24000
```

- [ ] **Step 2: Verify RED**

Run: `.venv/bin/python -m pytest tests/local/test_kokoro.py -q`

- [ ] **Step 3: Implement**

Cache `KokoroVietnamese` instances by voice, load lazily from the existing project package, run synchronous inference through `asyncio.to_thread` when called by Streamlit, reject empty audio, and write mono WAV at 24 kHz.

- [ ] **Step 4: Verify GREEN and commit**

Commit `feat: replace Edge TTS with Kokoro Vietnamese`.

### Task 5: Local scene pipeline

**Files:**
- Create: `pixelle_video/local/pipeline.py`
- Create: `tests/local/test_pipeline.py`

- [ ] **Step 1: Write failing orchestration tests**

Use fake Gemini/Kokoro/frame/video services. Assert manual script and uploaded images work without network; assert generated artifacts survive a later rendering failure.

- [ ] **Step 2: Verify RED**

Run: `.venv/bin/python -m pytest tests/local/test_pipeline.py -q`

- [ ] **Step 3: Implement**

```python
class LocalVideoPipeline:
    async def run(self, request, progress=None) -> LocalVideoResult:
        scenes = self.resolve_scenes(request)
        for scene in scenes:
            image = self.resolve_image(scene, request)
            audio = await self.kokoro.synthesize_async(scene.narration, ...)
            frame = await self.frames.generate_frame(...)
            segment = self.video.create_video_from_image(...)
        final = self.video.concat_videos(segments, ...)
        return LocalVideoResult(...)
```

Store request, scenes, images, WAV, frames, segments, final MP4, and sanitized manifest under one job directory.

- [ ] **Step 4: Verify GREEN and commit**

Commit `feat: add local-only video pipeline`.

### Task 6: Replace Streamlit Home workflow

**Files:**
- Create: `web/pipelines/local_create.py`
- Modify: `web/pipelines/__init__.py`
- Modify: `web/pages/1_🎬_Home.py`
- Replace: `web/components/settings.py`
- Create: `tests/local/test_streamlit_imports.py`

- [ ] **Step 1: Write failing registration test**

```python
def test_only_local_pipeline_is_registered():
    import web.pipelines
    names = [item.name for item in get_all_pipeline_uis()]
    assert names == ["local_create"]
```

- [ ] **Step 2: Verify RED**

Run: `.venv/bin/python -m pytest tests/local/test_streamlit_imports.py -q`

- [ ] **Step 3: Implement local UI**

Expose topic/manual script, Gemini buttons, editable scenes, image uploads, voice/speed, template selector, progress, video preview, and job artifacts. Settings show only Gemini key status and Kokoro device.

- [ ] **Step 4: Verify health**

Start Streamlit on a test port, poll `/_stcore/health`, and assert `ok`.

- [ ] **Step 5: Commit**

Commit `feat: replace cloud tabs with local creation UI`.

### Task 7: Delete paid providers and cloud features

**Files:**
- Delete: `workflows/runninghub/`
- Delete: `pixelle_video/services/api_media.py`
- Delete: `pixelle_video/services/api_asset_analysis.py`
- Delete: `pixelle_video/services/api_services/`
- Delete: `web/pipelines/digital_human.py`
- Delete: `web/pipelines/action_transfer.py`
- Delete: `web/pipelines/i2v.py`
- Delete: legacy cloud pipeline files no longer imported
- Modify: `pixelle_video/service.py`
- Modify: `pixelle_video/config/schema.py`
- Modify: `pixelle_video/services/comfy_base_service.py`
- Modify: `config.example.yaml`
- Modify: `pyproject.toml`
- Create: `tests/local/test_no_paid_providers.py`

- [ ] **Step 1: Write a failing removal test**

```python
FORBIDDEN = {"openai", "dashscope", "runninghub", "kling", "seedream"}

def test_paid_dependencies_and_workflows_are_absent(project_root):
    pyproject = (project_root / "pyproject.toml").read_text().lower()
    assert not (FORBIDDEN & set(re.findall(r'\"([a-z0-9_-]+)', pyproject)))
    assert not (project_root / "workflows/runninghub").exists()
```

Also scan executable Python outside docs/tests for forbidden imports and cloud URLs.

- [ ] **Step 2: Verify RED**

Run: `.venv/bin/python -m pytest tests/local/test_no_paid_providers.py -q`

- [ ] **Step 3: Delete cloud code and simplify core**

Remove paid modules/dependencies and every remaining import/registration/config field. Keep only local renderer, persistence, Gemini, Kokoro, and local pipeline.

- [ ] **Step 4: Rebuild environment**

Run `uv sync` or editable install from the simplified `pyproject.toml`; run package compatibility check.

- [ ] **Step 5: Verify GREEN and commit**

Run the complete test suite and commit `refactor: remove paid cloud providers`.

### Task 8: Real smoke test and cutover

**Files:**
- Create: `.env.example`
- Update: `README.md`

- [ ] **Step 1: Document safe keys and commands**

Document common/separate Gemini keys, Kokoro model download, launch command, manual fallback, artifacts, and privacy rules. Do not include actual keys.

- [ ] **Step 2: Real Kokoro smoke**

Generate a short Vietnamese WAV with a cached voicepack and verify 24 kHz audio.

- [ ] **Step 3: Real local render smoke**

Use manual script + uploaded fixture image + Kokoro to create MP4; verify video/audio streams with ffprobe.

- [ ] **Step 4: Optional real Gemini smoke**

Only if environment keys are already configured, generate one short script and one image. Never print response metadata containing credentials.

- [ ] **Step 5: Cut over server**

Stop the old process, start simplified `main-video-local`, verify Streamlit health, and retain logs.

- [ ] **Step 6: Final verification**

Run all tests, import scan, dependency check, secret scan, Streamlit health, and Git status. Commit documentation as `docs: document local-only workflow`.
