import json
import shutil
import subprocess

import numpy as np
import pytest
import soundfile as sf
from PIL import Image

from auto_video_creator.render import MoviePyRenderer, allocate_durations


def test_allocate_durations_cover_audio():
    values = allocate_durations(10.0, 3)
    assert len(values) == 3
    assert abs(sum(values) - 10.0) < 0.001
    assert all(value > 0 for value in values)


@pytest.mark.skipif(not shutil.which("ffprobe"), reason="ffprobe is required")
def test_renderer_creates_video_and_audio_streams(tmp_path):
    image = tmp_path / "image.png"
    audio = tmp_path / "audio.wav"
    subtitle = tmp_path / "subtitle.srt"
    output = tmp_path / "video.mp4"
    Image.new("RGB", (96, 64), "navy").save(image)
    sf.write(audio, np.zeros(12000, dtype=np.float32), 24000)
    subtitle.write_text(
        "1\n00:00:00,000 --> 00:00:00,400\nXin chào\n",
        encoding="utf-8",
    )

    MoviePyRenderer(test_size=(160, 90), fps=12).render(
        [image], audio, subtitle, output, "16:9"
    )

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(output)],
        check=True,
        capture_output=True,
        text=True,
    )
    streams = json.loads(probe.stdout)["streams"]
    assert {stream["codec_type"] for stream in streams} == {"video", "audio"}
    video = next(stream for stream in streams if stream["codec_type"] == "video")
    assert (video["width"], video["height"]) == (160, 90)
