from __future__ import annotations

import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


def _path(root: Path, value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else root / path


@dataclass(frozen=True)
class Settings:
    root: Path
    output_dir: Path
    asset_dir: Path
    gemini_api_key: str | None
    gemini_image_model: str
    whisper_model: str
    whisper_device: str
    whisper_compute_type: str
    youtube_client_secrets: Path | None
    youtube_token_path: Path

    @classmethod
    def from_env(cls, root: str | Path | None = None) -> "Settings":
        project_root = Path(root or Path.cwd()).expanduser().resolve()
        try:
            from dotenv import load_dotenv

            load_dotenv(project_root / ".env", override=False)
        except ImportError:
            pass

        client_value = os.getenv("YOUTUBE_CLIENT_SECRETS", "").strip()
        return cls(
            root=project_root,
            output_dir=_path(project_root, os.getenv("AUTO_VIDEO_OUTPUT_DIR", "outputs")),
            asset_dir=_path(project_root, os.getenv("AUTO_VIDEO_ASSET_DIR", "assets/images")),
            gemini_api_key=os.getenv("GEMINI_API_KEY") or None,
            gemini_image_model=os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image"),
            whisper_model=os.getenv("WHISPER_MODEL", "small"),
            whisper_device=os.getenv("WHISPER_DEVICE", "cpu"),
            whisper_compute_type=os.getenv("WHISPER_COMPUTE_TYPE", "int8"),
            youtube_client_secrets=_path(project_root, client_value) if client_value else None,
            youtube_token_path=_path(
                project_root,
                os.getenv("YOUTUBE_TOKEN_PATH", ".secrets/youtube_token.json"),
            ),
        )

    def public_dict(self) -> dict[str, Any]:
        values = asdict(self)
        values.pop("gemini_api_key", None)
        values["gemini_configured"] = bool(self.gemini_api_key)
        values["youtube_configured"] = bool(
            self.youtube_client_secrets and self.youtube_client_secrets.exists()
        )
        return {
            key: str(value) if isinstance(value, Path) else value
            for key, value in values.items()
        }
