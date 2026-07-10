# Copyright (C) 2025 AIDC-AI
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#     http://www.apache.org/licenses/LICENSE-2.0

"""
Local video request and scene models (Expanded for multi-voice & custom duration)
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class Scene:
    index: int
    narration: str
    image_prompt: str
    voice_id: Optional[str] = None  # Voice override for this scene (for podcast/dialogue)
    duration: Optional[float] = None  # Minimum duration override for this scene

    def __post_init__(self):
        if self.index < 1:
            raise ValueError("Scene index must be >= 1")
        if not self.narration or not self.narration.strip():
            raise ValueError("Narration cannot be empty")
        if not self.image_prompt or not self.image_prompt.strip():
            raise ValueError("Image prompt cannot be empty")

@dataclass
class LocalVideoRequest:
    topic: Optional[str] = None
    scenes: Optional[List[Scene]] = None
    images: Optional[Dict[int, str]] = None  # key is scene index (1-based), value is image path/url
    voice: str = "diem_trinh"
    speed: float = 1.0
    template: str = "1080x1920/image_default.html"
    scene_count: int = 5
    bgm_path: Optional[str] = None
    bgm_volume: float = 0.2
    tts_engine: str = "kokoro"

    def __post_init__(self):
        if not self.topic and not self.scenes:
            raise ValueError("Either topic or scenes must be provided")
        if self.speed < 0.5 or self.speed > 2.0:
            raise ValueError("Speed must be between 0.5 and 2.0")
        if not self.voice or not self.voice.strip():
            raise ValueError("Voice cannot be empty")

@dataclass
class LocalVideoResult:
    video_path: str
    job_dir: str
    scenes: List[Scene]
    manifest_path: str
