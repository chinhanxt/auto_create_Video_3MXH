# Local-Only Gemini and Kokoro Design

## Goal

Simplify Pixelle Video into a local-first Streamlit application that creates
Vietnamese videos using Gemini for scripts and images, Kokoro Vietnamese for
speech, the existing HTML/Playwright templates for frames, and FFmpeg for final
video composition.

## End-to-end flow

```text
Topic or manual script
  -> Gemini script generation (optional)
  -> Scene splitting
  -> Gemini image generation or manual image upload
  -> Kokoro Vietnamese WAV per scene
  -> Pixelle HTML template + Playwright frame
  -> Pixelle FFmpeg segment
  -> Concatenated MP4
```

The application keeps a manual fallback for scripts and images whenever Gemini
is unavailable or its free quota is exhausted.

## Configuration

Secrets are loaded from environment variables only:

- `GEMINI_SCRIPT_API_KEY`, falling back to `GEMINI_API_KEY`.
- `GEMINI_IMAGE_API_KEY`, falling back to `GEMINI_API_KEY`.

The application never logs key values. Existing files named
`model/AI_gemini/key*` are not read, copied, or committed.

Configurable local options:

- Gemini text and image model names.
- Kokoro voice and speech speed.
- Pixelle HTML template.
- Output directory and video profile.

## Components retained

- Streamlit application shell and History page.
- Internationalization infrastructure.
- All HTML templates and visual resources.
- `HTMLFrameGenerator` and template utilities.
- `VideoService` and FFmpeg composition.
- Persistence/history services.
- Apache-2.0 LICENSE, NOTICE, and upstream copyright headers.

## Components removed

- RunningHub workflows, configuration, and execution branches.
- OpenAI image/LLM providers.
- DashScope image/video/VLM providers.
- Kling and Seedream providers.
- Cloud asset-analysis services.
- Digital Human, Action Transfer, and cloud I2V UI pipelines.
- Cloud-only API routes and schemas with no remaining local consumer.
- `openai`, `dashscope`, and other provider-only dependencies.
- Edge TTS after Kokoro replacement passes tests.

No paid provider may remain importable, configurable, or visible in the UI.

## Local service boundaries

### Gemini service

Provides two explicit operations:

- Generate a structured Vietnamese script from a topic.
- Generate one image for a scene.

The service accepts an injected client for tests and converts provider errors
into user-facing retry/manual-fallback messages.

### Kokoro service

Wraps the existing `model/Kokoro` package without copying model weights. It
generates mono 24 kHz WAV and supports named Vietnamese voices and speed.

### Local pipeline

Accepts topic, optional manual script, optional uploaded images, metadata,
voice, speed, and template. It stores every job in its own output directory.
Completed artifacts remain available if a later stage fails.

### Streamlit UI

The Home page exposes one workflow with:

- Topic and manual-script fields.
- Gemini generation buttons.
- Manual image upload fallback.
- Scene preview/editing.
- Kokoro voice and speed.
- Template selector and output preview.

History and template appearance remain consistent with upstream.

## Error handling

- Missing Gemini key: manual mode remains usable.
- Gemini quota/network failure: retain existing text/images and show fallback.
- Kokoro/model failure: retain scene data and images.
- Playwright failure: retain script, audio, and images.
- FFmpeg failure: retain rendered frames and segment audio.
- No error message or artifact contains secrets.

## Testing strategy

- Unit tests use fake Gemini and Kokoro clients and consume no quota.
- Import tests prove removed provider modules are no longer referenced.
- Dependency tests prove paid SDKs are absent from `pyproject.toml`.
- Playwright creates a real PNG from an upstream template.
- FFmpeg creates a real MP4 with audio and video streams.
- Streamlit health must remain `ok` after each deletion group.
- A final manual smoke test uses real Gemini free quota and the cached Kokoro
  model.

## Completion criteria

1. The UI contains no paid provider or cloud workflow.
2. The application starts without OpenAI, DashScope, Kling, Seedream, or
   RunningHub packages/configuration.
3. Manual script + uploaded image can create a video without network access.
4. Gemini can generate script and images when free-quota keys are configured.
5. Kokoro produces Vietnamese WAV used by the Pixelle renderer.
6. Playwright and FFmpeg produce a valid final MP4.
