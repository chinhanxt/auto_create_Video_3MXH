import pytest
from unittest.mock import MagicMock
from pixelle_video.local.gemini import GeminiService, GeminiUnavailable
from pixelle_video.local.models import Scene

@pytest.fixture
def fake_client():
    client = MagicMock()
    
    # Mock generate_content for script generation
    mock_content_response = MagicMock()
    mock_content_response.text = """
    [
      {"index": 1, "narration": "Cảnh một giới thiệu về lòng biết ơn.", "image_prompt": "A peaceful landscape with a warm sunset"},
      {"index": 2, "narration": "Cảnh hai tiếp tục nói về sự trân trọng cuộc sống.", "image_prompt": "A close up of hands holding a small plant"}
    ]
    """
    client.models.generate_content.return_value = mock_content_response
    
    # Mock generate_images for image generation
    from PIL import Image
    import io
    img = Image.new("RGB", (1, 1), color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    
    mock_images_response = MagicMock()
    mock_image = MagicMock()
    mock_image.image_bytes = png_bytes
    mock_generated_image = MagicMock()
    mock_generated_image.image = mock_image
    mock_images_response.generated_images = [mock_generated_image]
    
    client.models.generate_images.return_value = mock_images_response
    return client

def test_generate_script_returns_scenes(fake_client):
    service = GeminiService(script_client=fake_client, image_client=fake_client)
    scenes = service.generate_script("Lòng biết ơn", scene_count=2)
    assert len(scenes) == 2
    assert [scene.index for scene in scenes] == [1, 2]
    assert scenes[0].narration == "Cảnh một giới thiệu về lòng biết ơn."
    assert scenes[1].image_prompt == "A close up of hands holding a small plant"

def test_generate_image_saves_bytes(tmp_path, fake_client):
    service = GeminiService(script_client=fake_client, image_client=fake_client)
    output = tmp_path / "output.png"
    result_path = service.generate_image("A beautiful sunset", str(output))
    assert result_path == str(output)
    assert output.exists()
    assert len(output.read_bytes()) > 0

def test_missing_key_keeps_manual_mode():
    service = GeminiService(script_client=None, image_client=None)
    with pytest.raises(GeminiUnavailable):
        service.generate_script("topic", 2)
        
    with pytest.raises(GeminiUnavailable):
        service.generate_image("prompt", "out.png")
