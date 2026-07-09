from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable
from uuid import uuid4

from .config import Settings
from .models import JobArtifacts, PipelineResult, VideoRequest


ProgressCallback = Callable[[str, float], None]


class PipelineError(RuntimeError):
    def __init__(
        self,
        stage: str,
        message: str,
        job_dir: Path,
        manifest: Path,
    ) -> None:
        super().__init__(f"[{stage}] {message}")
        self.stage = stage
        self.job_dir = job_dir
        self.manifest = manifest


def _write_json(path: Path, value: dict[str, Any]) -> None:
    temporary = path.with_suffix(f"{path.suffix}.tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary.replace(path)


class Pipeline:
    def __init__(
        self,
        settings: Settings,
        image_provider: Any,
        tts: Any,
        subtitles: Any,
        renderer: Any,
    ) -> None:
        self.settings = settings
        self.image_provider = image_provider
        self.tts = tts
        self.subtitles = subtitles
        self.renderer = renderer

    def run(
        self,
        request: VideoRequest,
        progress: ProgressCallback | None = None,
    ) -> PipelineResult:
        callback = progress or (lambda stage, ratio: None)
        job_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + f"-{uuid4().hex[:8]}"
        job_dir = self.settings.output_dir / job_id
        images_dir = job_dir / "images"
        manifest_path = job_dir / "manifest.json"
        job_dir.mkdir(parents=True, exist_ok=False)
        _write_json(job_dir / "request.json", request.public_dict())
        _write_json(
            job_dir / "metadata.json",
            {
                "title": request.title,
                "description": request.description,
                "tags": request.tag_list,
            },
        )
        manifest: dict[str, Any] = {
            "job_id": job_id,
            "status": "running",
            "completed_stages": [],
            "created_at": datetime.now(UTC).isoformat(),
        }
        _write_json(manifest_path, manifest)

        stage = "images"
        try:
            callback(stage, 0.05)
            batch = self.image_provider.generate(
                request.image_prompt,
                request.image_count,
                images_dir,
                request.profile.value,
            )
            manifest["image_source"] = batch.source
            manifest["completed_stages"].append(stage)
            _write_json(manifest_path, manifest)

            stage = "tts"
            callback(stage, 0.3)
            audio_path = job_dir / "voiceover.wav"
            self.tts.synthesize(
                request.script,
                audio_path,
                voice=request.voice,
                speed=request.speed,
            )
            manifest["completed_stages"].append(stage)
            _write_json(manifest_path, manifest)

            stage = "subtitles"
            callback(stage, 0.55)
            subtitle_path = job_dir / "subtitles.srt"
            self.subtitles.transcribe(audio_path, subtitle_path)
            manifest["completed_stages"].append(stage)
            _write_json(manifest_path, manifest)

            stage = "render"
            callback(stage, 0.7)
            video_path = job_dir / "video.mp4"
            self.renderer.render(
                batch.paths,
                audio_path,
                subtitle_path,
                video_path,
                request.profile,
            )
            manifest["completed_stages"].append(stage)
            manifest["status"] = "completed"
            manifest["artifacts"] = {
                "images": [str(path.relative_to(job_dir)) for path in batch.paths],
                "audio": audio_path.name,
                "subtitles": subtitle_path.name,
                "video": video_path.name,
            }
            _write_json(manifest_path, manifest)
            callback("completed", 1.0)
            return PipelineResult(
                job_id=job_id,
                image_source=batch.source,
                artifacts=JobArtifacts(
                    job_dir=job_dir,
                    images=batch.paths,
                    audio=audio_path,
                    subtitles=subtitle_path,
                    video=video_path,
                    manifest=manifest_path,
                ),
            )
        except Exception as exc:
            manifest["status"] = "failed"
            manifest["failed_stage"] = stage
            manifest["error"] = str(exc)
            _write_json(manifest_path, manifest)
            (job_dir / "pipeline.log").write_text(
                f"{datetime.now(UTC).isoformat()} [{stage}] {type(exc).__name__}: {exc}\n",
                encoding="utf-8",
            )
            raise PipelineError(stage, str(exc), job_dir, manifest_path) from exc
