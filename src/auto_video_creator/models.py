from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
from typing import Any


class VideoProfile(str, Enum):
    LANDSCAPE = "16:9"
    PORTRAIT = "9:16"

    @property
    def size(self) -> tuple[int, int]:
        return (1920, 1080) if self is self.LANDSCAPE else (1080, 1920)


@dataclass(frozen=True)
class VideoRequest:
    script: str
    image_prompt: str
    title: str
    description: str = ""
    tags: str | list[str] = ""
    voice: str = "diem_trinh"
    speed: float = 1.0
    profile: VideoProfile = VideoProfile.LANDSCAPE
    image_source: str = "auto"
    image_count: int = 4
    whisper_model: str | None = None

    def __post_init__(self) -> None:
        if not self.script.strip():
            raise ValueError("Vui lòng nhập kịch bản.")
        if not self.title.strip():
            raise ValueError("Vui lòng nhập tiêu đề.")
        if self.speed <= 0:
            raise ValueError("Tốc độ đọc phải lớn hơn 0.")
        if self.image_count < 1:
            raise ValueError("Số ảnh phải lớn hơn 0.")
        if self.image_source not in {"auto", "gemini", "local"}:
            raise ValueError("Nguồn ảnh không hợp lệ.")

    @property
    def tag_list(self) -> list[str]:
        raw = self.tags if isinstance(self.tags, list) else self.tags.split(",")
        return list(dict.fromkeys(tag.strip() for tag in raw if tag.strip()))

    def public_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["profile"] = self.profile.value
        data["tags"] = self.tag_list
        return data


@dataclass(frozen=True)
class JobArtifacts:
    job_dir: Path
    images: tuple[Path, ...] = ()
    audio: Path | None = None
    subtitles: Path | None = None
    video: Path | None = None
    manifest: Path | None = None


@dataclass(frozen=True)
class PipelineResult:
    job_id: str
    artifacts: JobArtifacts
    image_source: str
    youtube_url: str | None = None
