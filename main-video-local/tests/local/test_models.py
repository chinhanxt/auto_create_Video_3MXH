import pytest
from pixelle_video.local.models import Scene, LocalVideoRequest, LocalVideoResult

def test_scene_validation():
    with pytest.raises(ValueError):
        Scene(index=0, narration="", image_prompt="prompt")
    with pytest.raises(ValueError):
        Scene(index=1, narration="narration", image_prompt="")
    
    scene = Scene(index=1, narration="Xin chào", image_prompt="Một phong cảnh đẹp")
    assert scene.index == 1
    assert scene.narration == "Xin chào"
    assert scene.image_prompt == "Một phong cảnh đẹp"

def test_request_validation():
    # Valid request
    req = LocalVideoRequest(
        topic="Lòng biết ơn",
        voice="diem_trinh",
        speed=1.0,
        template="1080x1920/image_default.html"
    )
    assert req.topic == "Lòng biết ơn"
    
    # Invalid speed
    with pytest.raises(ValueError):
        LocalVideoRequest(topic="Topic", speed=0.1)
    with pytest.raises(ValueError):
        LocalVideoRequest(topic="Topic", speed=3.0)
        
    # Either topic or scenes must be present
    with pytest.raises(ValueError):
        LocalVideoRequest(topic=None, scenes=None)
