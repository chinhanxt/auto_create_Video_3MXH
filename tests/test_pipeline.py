import json
from pathlib import Path

import pytest

from auto_video_creator.config import Settings
from auto_video_creator.images import ImageBatch
from auto_video_creator.models import VideoRequest
from auto_video_creator.pipeline import Pipeline, PipelineError


class FakeImages:
    def generate(self, prompt, count, output_dir, profile):
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / "001.png"
        path.write_bytes(b"image")
        return ImageBatch((path,), "fake")


class FakeTTS:
    def synthesize(self, text, output, voice, speed):
        Path(output).write_bytes(b"wave")


class FakeSubtitles:
    def transcribe(self, audio, output):
        Path(output).write_text("subtitle", encoding="utf-8")
        return Path(output)


class BrokenSubtitles:
    def transcribe(self, audio, output):
        raise RuntimeError("whisper failed")


class FakeRenderer:
    def render(self, images, audio, subtitles, output, profile):
        Path(output).write_bytes(b"video")
        return Path(output)


def _request():
    return VideoRequest(script="Xin chào", image_prompt="Cảnh đẹp", title="Demo")


def test_pipeline_writes_artifacts_and_manifest(tmp_path):
    pipeline = Pipeline(
        Settings.from_env(tmp_path),
        FakeImages(),
        FakeTTS(),
        FakeSubtitles(),
        FakeRenderer(),
    )
    result = pipeline.run(_request())
    manifest = json.loads(result.artifacts.manifest.read_text(encoding="utf-8"))
    assert result.artifacts.video.exists()
    assert manifest["status"] == "completed"
    assert manifest["image_source"] == "fake"


def test_pipeline_keeps_audio_when_subtitles_fail(tmp_path):
    pipeline = Pipeline(
        Settings.from_env(tmp_path),
        FakeImages(),
        FakeTTS(),
        BrokenSubtitles(),
        FakeRenderer(),
    )
    with pytest.raises(PipelineError) as caught:
        pipeline.run(_request())
    manifest = json.loads(caught.value.manifest.read_text(encoding="utf-8"))
    assert manifest["failed_stage"] == "subtitles"
    assert (caught.value.job_dir / "voiceover.wav").exists()
