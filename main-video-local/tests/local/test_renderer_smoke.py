import pytest
from pixelle_video.services.frame_html import HTMLFrameGenerator
from pixelle_video.services.video import VideoService

@pytest.mark.asyncio
async def test_html_frame_and_ffmpeg_video(tmp_path, template_path, image_fixture, wav_fixture):
    frame = tmp_path / "frame.png"
    video = tmp_path / "video.mp4"
    generator = HTMLFrameGenerator(str(template_path))
    await generator.generate_frame("Tiêu đề", "Nội dung", str(image_fixture), output_path=str(frame))
    await generator.close_browser()
    VideoService().create_video_from_image(str(frame), str(wav_fixture), str(video), fps=12)
    assert frame.exists() and video.exists()
