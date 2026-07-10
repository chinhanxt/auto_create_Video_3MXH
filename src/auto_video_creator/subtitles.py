from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Segment:
    start: float
    end: float
    text: str


def _timestamp(seconds: float) -> str:
    milliseconds = max(0, round(seconds * 1000))
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    whole_seconds, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d},{milliseconds:03d}"


def write_srt(segments: list[Segment], output: str | Path) -> Path:
    blocks: list[str] = []
    for segment in segments:
        text = segment.text.strip()
        if not text:
            continue
        blocks.append(
            f"{len(blocks) + 1}\n"
            f"{_timestamp(segment.start)} --> {_timestamp(segment.end)}\n"
            f"{text}"
        )
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n\n".join(blocks) + ("\n" if blocks else ""), encoding="utf-8")
    return path


class FasterWhisperTranscriber:
    def __init__(
        self,
        model_name: str = "small",
        *,
        device: str = "cpu",
        compute_type: str = "int8",
        model: Any | None = None,
    ) -> None:
        self.model_name = model_name
        self.device = device
        self.compute_type = compute_type
        self._model = model

    def _get_model(self) -> Any:
        if self._model is None:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(
                self.model_name,
                device=self.device,
                compute_type=self.compute_type,
            )
        return self._model

    def transcribe(self, audio: str | Path, output: str | Path) -> Path:
        raw_segments, _ = self._get_model().transcribe(
            str(audio),
            language="vi",
            vad_filter=True,
        )
        segments = [
            Segment(float(item.start), float(item.end), str(item.text))
            for item in raw_segments
        ]
        if not any(segment.text.strip() for segment in segments):
            raise RuntimeError("Whisper không tạo được phụ đề.")
        return write_srt(segments, output)

    def transcribe_words(self, audio: str | Path) -> list[dict[str, Any]]:
        raw_segments, _ = self._get_model().transcribe(
            str(audio),
            language="vi",
            vad_filter=True,
            word_timestamps=True,
        )
        words = []
        for segment in raw_segments:
            if segment.words:
                for word in segment.words:
                    words.append({
                        "word": word.word.strip(),
                        "start": float(word.start),
                        "end": float(word.end)
                    })
        return words
