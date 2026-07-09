from auto_video_creator.config import Settings


def test_settings_use_safe_defaults(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    settings = Settings.from_env(root=tmp_path)
    assert settings.output_dir == tmp_path / "outputs"
    assert settings.gemini_api_key is None


def test_public_dict_redacts_secrets(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "secret-value")
    settings = Settings.from_env(root=tmp_path)
    assert "secret-value" not in str(settings.public_dict())
