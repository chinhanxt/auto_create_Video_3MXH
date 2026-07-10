import pytest
import numpy as np
import soundfile
from unittest.mock import MagicMock
from pixelle_video.local.kokoro import KokoroService

@pytest.fixture
def fake_engine():
    engine = MagicMock()
    # Return 1 second of silence (24000 samples)
    engine.synthesize.return_value = (np.zeros(24000, dtype=np.float32), "phonemes")
    return engine

def test_kokoro_writes_24khz_wav(tmp_path, fake_engine):
    output = tmp_path / "voice.wav"
    service = KokoroService(engine_factory=lambda voice: fake_engine)
    
    result_path = service.synthesize("Xin chào", str(output), voice="diem_trinh", speed=1.0)
    assert result_path == str(output)
    assert output.exists()
    
    data, sample_rate = soundfile.read(str(output))
    assert sample_rate == 24000
    assert len(data) == 24000

@pytest.mark.asyncio
async def test_kokoro_synthesize_async(tmp_path, fake_engine):
    output = tmp_path / "voice_async.wav"
    service = KokoroService(engine_factory=lambda voice: fake_engine)
    
    result_path = await service.synthesize_async("Xin chào", str(output), voice="diem_trinh", speed=1.0)
    assert result_path == str(output)
    assert output.exists()
