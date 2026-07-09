import pytest

from auto_video_creator.models import VideoProfile, VideoRequest


def test_profile_dimensions():
    assert VideoProfile.LANDSCAPE.size == (1920, 1080)
    assert VideoProfile.PORTRAIT.size == (1080, 1920)


def test_request_rejects_blank_script():
    with pytest.raises(ValueError, match="kịch bản"):
        VideoRequest(script=" ", image_prompt="", title="Video")


def test_request_normalizes_tags():
    request = VideoRequest(
        script="Xin chào.",
        image_prompt="phong cảnh",
        title="A",
        tags="a, b, a",
    )
    assert request.tag_list == ["a", "b"]
