import os
import wave
import struct
import pytest
from pathlib import Path
from PIL import Image

@pytest.fixture
def project_root():
    return Path(__file__).parent.parent.parent

@pytest.fixture
def template_path(project_root):
    path = project_root / "templates" / "1080x1920" / "image_default.html"
    return path

@pytest.fixture
def image_fixture(tmp_path):
    img_path = tmp_path / "test_image.png"
    # Create a simple 100x100 solid color image
    img = Image.new("RGB", (100, 100), color="blue")
    img.save(img_path)
    return img_path

@pytest.fixture
def wav_fixture(tmp_path):
    wav_path = tmp_path / "test_audio.wav"
    # Create a 1-second silent mono WAV file at 24kHz
    sample_rate = 24000
    duration = 1.0
    num_samples = int(sample_rate * duration)
    
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)  # 16-bit
        w.setframerate(sample_rate)
        # Write silence (zeros)
        data = struct.pack("<" + "h" * num_samples, *([0] * num_samples))
        w.writeframes(data)
        
    return wav_path
