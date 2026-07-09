from auto_video_creator.cli import preflight
from auto_video_creator.config import Settings


def test_preflight_never_exposes_secret(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "do-not-print")
    report = preflight(Settings.from_env(tmp_path))
    assert "do-not-print" not in str(report)
    assert report["python"]["ok"] is True
    assert "ffmpeg" in report


def test_preflight_does_not_count_gitkeep_as_an_image(tmp_path):
    assets = tmp_path / "assets" / "images"
    assets.mkdir(parents=True)
    (assets / ".gitkeep").touch()
    report = preflight(Settings.from_env(tmp_path))
    assert report["assets"]["ok"] is False
