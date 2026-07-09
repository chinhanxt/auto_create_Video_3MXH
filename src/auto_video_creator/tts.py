from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf


@dataclass(frozen=True)
class TTSResult:
    path: Path
    phonemes: str
    sample_rate: int = 24000


class KokoroTTS:
    def __init__(
        self,
        *,
        engine: Any | None = None,
        kokoro_root: str | Path | None = None,
        device: str = "cuda",
    ) -> None:
        self.injected_engine = engine
        self.kokoro_root = Path(kokoro_root) if kokoro_root else None
        self.device = device
        self._engines: dict[str, Any] = {}

    def _engine(self, voice: str) -> Any:
        if self.injected_engine is not None:
            return self.injected_engine
        if voice not in self._engines:
            if self.kokoro_root:
                source = str(self.kokoro_root / "src")
                if source not in sys.path:
                    sys.path.insert(0, source)
            from kokoro_vietnamese import KokoroVietnamese

            self._engines[voice] = KokoroVietnamese(device=self.device, voice=voice)
        return self._engines[voice]

    def synthesize(
        self,
        text: str,
        output: str | Path,
        *,
        voice: str,
        speed: float,
    ) -> TTSResult:
        if not text.strip():
            raise ValueError("Kịch bản TTS đang trống.")
        audio, phonemes = self._engine(voice).synthesize(text, speed=float(speed))
        samples = np.asarray(audio, dtype=np.float32)
        if samples.size == 0:
            raise RuntimeError("Kokoro không tạo được audio.")
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        sf.write(path, samples, 24000)
        return TTSResult(path=path, phonemes=phonemes)
