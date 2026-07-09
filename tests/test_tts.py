import numpy as np
import soundfile as sf

from auto_video_creator.tts import KokoroTTS


class FakeEngine:
    def synthesize(self, text, speed):
        return np.zeros(2400, dtype=np.float32), "phonemes"


def test_tts_writes_24khz_wav(tmp_path):
    output = tmp_path / "voice.wav"
    result = KokoroTTS(engine=FakeEngine()).synthesize(
        "Xin chào",
        output,
        voice="diem_trinh",
        speed=1.0,
    )
    _, rate = sf.read(output)
    assert rate == 24000
    assert result.phonemes == "phonemes"
