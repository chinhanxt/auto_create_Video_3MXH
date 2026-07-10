import pytest
from pixelle_video.local.config import LocalSettings

def test_separate_keys_fall_back_to_common(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "common")
    monkeypatch.delenv("GEMINI_SCRIPT_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_IMAGE_API_KEY", raising=False)
    
    settings = LocalSettings.from_env()
    assert settings.script_api_key == "common"
    assert settings.image_api_key == "common"
    assert "common" not in str(settings.public_status())

def test_separate_keys_take_precedence(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "common")
    monkeypatch.setenv("GEMINI_SCRIPT_API_KEY", "script-key")
    monkeypatch.setenv("GEMINI_IMAGE_API_KEY", "image-key")
    
    settings = LocalSettings.from_env()
    assert settings.script_api_key == "script-key"
    assert settings.image_api_key == "image-key"
