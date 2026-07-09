from auto_video_creator.app import build_app


def test_build_app_without_loading_models():
    app = build_app(pipeline_factory=lambda source, whisper: None)
    assert app is not None
