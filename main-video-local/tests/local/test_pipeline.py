import pytest
import os
import json
from unittest.mock import MagicMock, AsyncMock
from pixelle_video.local.models import Scene, LocalVideoRequest, LocalVideoResult
from pixelle_video.local.pipeline import LocalVideoPipeline

@pytest.fixture
def mock_gemini():
    service = MagicMock()
    service.generate_script.return_value = [
        Scene(index=1, narration="Cảnh một", image_prompt="Cảnh một ảnh"),
        Scene(index=2, narration="Cảnh hai", image_prompt="Cảnh hai ảnh")
    ]
    service.generate_image.side_effect = lambda prompt, path: open(path, "w").close() or path
    return service

@pytest.fixture
def mock_kokoro():
    service = MagicMock()
    service.synthesize_async = AsyncMock(side_effect=lambda text, path, voice, speed: open(path, "w").close() or path)
    return service

@pytest.fixture
def mock_frame_generator():
    generator = MagicMock()
    generator.generate_frame = AsyncMock(side_effect=lambda title, text, image, output_path=None: open(output_path, "w").close() or output_path)
    return generator

@pytest.fixture
def mock_video_service():
    service = MagicMock()
    service.create_video_from_image.side_effect = lambda image, audio, output, fps=30: open(output, "w").close() or output
    service.concat_videos.side_effect = lambda videos, output: open(output, "w").close() or output
    return service

@pytest.mark.asyncio
async def test_pipeline_run_success(tmp_path, mock_gemini, mock_kokoro, mock_frame_generator, mock_video_service):
    pipeline = LocalVideoPipeline(
        gemini=mock_gemini,
        kokoro=mock_kokoro,
        frame_generator_factory=lambda template: mock_frame_generator,
        video_service=mock_video_service,
        jobs_dir=tmp_path / "jobs"
    )
    
    req = LocalVideoRequest(
        topic="Lòng biết ơn",
        voice="diem_trinh",
        speed=1.0,
        template="1080x1920/image_default.html"
    )
    
    result = await pipeline.run(req)
    
    assert isinstance(result, LocalVideoResult)
    assert os.path.exists(result.video_path)
    assert os.path.exists(result.manifest_path)
    assert len(result.scenes) == 2
    
    with open(result.manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    assert manifest["topic"] == "Lòng biết ơn"
    assert len(manifest["scenes"]) == 2

@pytest.mark.asyncio
async def test_pipeline_manual_script_and_uploaded_images(tmp_path, mock_gemini, mock_kokoro, mock_frame_generator, mock_video_service):
    pipeline = LocalVideoPipeline(
        gemini=mock_gemini,
        kokoro=mock_kokoro,
        frame_generator_factory=lambda template: mock_frame_generator,
        video_service=mock_video_service,
        jobs_dir=tmp_path / "jobs"
    )
    
    custom_img = tmp_path / "uploaded.png"
    custom_img.touch()
    
    req = LocalVideoRequest(
        scenes=[
            Scene(index=1, narration="Tự nhập cảnh một", image_prompt="Tự nhập ảnh một"),
            Scene(index=2, narration="Tự nhập cảnh hai", image_prompt="Tự nhập ảnh hai")
        ],
        images={2: str(custom_img)},
        voice="diem_trinh",
        speed=1.0,
        template="1080x1920/image_default.html"
    )
    
    result = await pipeline.run(req)
    
    assert len(result.scenes) == 2
    # assert gemini wasn't called for script
    mock_gemini.generate_script.assert_not_called()
    # assert gemini wasn't called for scene 2 image (since it was uploaded)
    mock_gemini.generate_image.assert_called_once()  # only for scene 1

@pytest.mark.asyncio
async def test_artifacts_survive_failure(tmp_path, mock_gemini, mock_kokoro, mock_frame_generator, mock_video_service):
    # Make video service fail on scene 2 rendering
    def failing_create_video(image, audio, output, fps=30):
        if "segment_2" in output:
            raise RuntimeError("FFmpeg failed")
        open(output, "w").close()
        return output
        
    mock_video_service.create_video_from_image.side_effect = failing_create_video
    
    pipeline = LocalVideoPipeline(
        gemini=mock_gemini,
        kokoro=mock_kokoro,
        frame_generator_factory=lambda template: mock_frame_generator,
        video_service=mock_video_service,
        jobs_dir=tmp_path / "jobs"
    )
    
    req = LocalVideoRequest(
        topic="Thất bại",
        voice="diem_trinh",
        speed=1.0,
        template="1080x1920/image_default.html"
    )
    
    with pytest.raises(RuntimeError) as exc_info:
        await pipeline.run(req)
        
    assert "FFmpeg failed" in str(exc_info.value)
    
    # Check that job directory and generated audio/image files still exist
    job_dirs = list((tmp_path / "jobs").iterdir())
    assert len(job_dirs) == 1
    job_dir = job_dirs[0]
    
    # Check if scene 1 video was created
    assert (job_dir / "scene_1" / "segment_1.mp4").exists()
    # Check if scene 2 audio and image exist (survived failure)
    assert (job_dir / "scene_2" / "audio_2.wav").exists()
    assert (job_dir / "scene_2" / "image_2.png").exists()
