import pytest
import os
from PIL import Image
from pixelle_video.local.models import Scene, LocalVideoRequest
from pixelle_video.local.pipeline import LocalVideoPipeline
from pixelle_video.local.gemini import GeminiService
from pixelle_video.local.kokoro import KokoroService

@pytest.mark.asyncio
async def test_real_local_render_smoke(tmp_path, template_path):
    # Create image fixture
    img_path = tmp_path / "fixture.png"
    img = Image.new("RGB", (100, 100), color="red")
    img.save(img_path)
    
    # Initialize real services (Gemini is not called because we use manual script and uploaded image)
    gemini = GeminiService(script_client=None, image_client=None)
    kokoro = KokoroService()
    
    pipeline = LocalVideoPipeline(
        gemini=gemini,
        kokoro=kokoro,
        jobs_dir=tmp_path / "jobs"
    )
    
    req = LocalVideoRequest(
        scenes=[
            Scene(index=1, narration="Chào mừng bạn đến với buổi kiểm thử thực tế.", image_prompt="No prompt needed")
        ],
        images={1: str(img_path)},
        voice="diem_trinh",
        speed=1.0,
        template=str(template_path)
    )
    
    result = await pipeline.run(req)
    assert os.path.exists(result.video_path)
    assert os.path.exists(result.manifest_path)
    assert os.path.getsize(result.video_path) > 0
