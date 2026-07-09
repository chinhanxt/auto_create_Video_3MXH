from __future__ import annotations

import shutil
from dataclasses import dataclass
from itertools import cycle, islice
from pathlib import Path
from typing import Protocol

from PIL import Image


SUPPORTED_IMAGES = {".png", ".jpg", ".jpeg", ".webp"}


@dataclass(frozen=True)
class ImageBatch:
    paths: tuple[Path, ...]
    source: str


class ImageProvider(Protocol):
    def generate(
        self,
        prompt: str,
        count: int,
        output_dir: Path,
        profile: str,
    ) -> ImageBatch: ...


def _validate(path: Path) -> None:
    with Image.open(path) as image:
        image.verify()


class LocalImageProvider:
    def __init__(self, asset_dir: str | Path) -> None:
        self.asset_dir = Path(asset_dir)

    def generate(
        self,
        prompt: str,
        count: int,
        output_dir: Path,
        profile: str,
    ) -> ImageBatch:
        del prompt, profile
        assets = sorted(
            path
            for path in self.asset_dir.glob("*")
            if path.is_file() and path.suffix.lower() in SUPPORTED_IMAGES
        )
        if not assets:
            raise FileNotFoundError(f"Kho ảnh local đang trống: {self.asset_dir}")
        output_dir.mkdir(parents=True, exist_ok=True)
        paths: list[Path] = []
        for index, source in enumerate(islice(cycle(assets), count), start=1):
            destination = output_dir / f"{index:03d}{source.suffix.lower()}"
            shutil.copy2(source, destination)
            _validate(destination)
            paths.append(destination)
        return ImageBatch(tuple(paths), "local")


class GeminiImageProvider:
    def __init__(self, api_key: str, model: str = "gemini-2.5-flash-image") -> None:
        if not api_key:
            raise ValueError("Gemini API key chưa được cấu hình.")
        self.api_key = api_key
        self.model = model

    def generate(
        self,
        prompt: str,
        count: int,
        output_dir: Path,
        profile: str,
    ) -> ImageBatch:
        from google import genai
        from google.genai import types

        output_dir.mkdir(parents=True, exist_ok=True)
        client = genai.Client(api_key=self.api_key)
        paths: list[Path] = []
        for index in range(1, count + 1):
            response = client.models.generate_content(
                model=self.model,
                contents=f"{prompt}\nAspect ratio: {profile}. No text or watermark.",
                config=types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"]),
            )
            image_data = next(
                (
                    part.inline_data.data
                    for part in response.parts
                    if getattr(part, "inline_data", None)
                    and getattr(part.inline_data, "data", None)
                ),
                None,
            )
            if not image_data:
                raise RuntimeError("Gemini không trả về dữ liệu ảnh.")
            destination = output_dir / f"{index:03d}.png"
            destination.write_bytes(image_data)
            _validate(destination)
            paths.append(destination)
        return ImageBatch(tuple(paths), "gemini")


class AutoImageProvider:
    def __init__(self, primary: ImageProvider | None, fallback: ImageProvider) -> None:
        self.primary = primary
        self.fallback = fallback

    def generate(
        self,
        prompt: str,
        count: int,
        output_dir: Path,
        profile: str,
    ) -> ImageBatch:
        if self.primary is not None:
            try:
                return self.primary.generate(prompt, count, output_dir, profile)
            except Exception:
                shutil.rmtree(output_dir, ignore_errors=True)
        return self.fallback.generate(prompt, count, output_dir, profile)
