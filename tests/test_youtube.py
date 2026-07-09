import pytest

from auto_video_creator.youtube import build_video_body


def test_scheduled_video_must_be_private():
    with pytest.raises(ValueError, match="private"):
        build_video_body("A", "B", [], "public", "2030-01-01T00:00:00Z")


def test_video_body_contains_metadata():
    body = build_video_body("A", "B", ["x"], "unlisted", None)
    assert body["snippet"]["tags"] == ["x"]
    assert body["status"]["privacyStatus"] == "unlisted"
