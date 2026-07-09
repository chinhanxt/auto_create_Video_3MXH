from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import gradio as gr

from .config import Settings
from .images import AutoImageProvider, GeminiImageProvider, LocalImageProvider
from .models import VideoProfile, VideoRequest
from .pipeline import Pipeline, PipelineError
from .render import MoviePyRenderer
from .subtitles import FasterWhisperTranscriber
from .tts import KokoroTTS
from .youtube import YouTubeUploader


VOICES = [
    "diem_trinh",
    "hung_thinh",
    "mai_linh",
    "mai_loan",
    "manh_dung",
    "my_yen",
    "ngoc_huyen",
    "phat_tai",
    "thanh_dat",
    "thuc_trinh",
    "tuan_ngoc",
    "storyvert",
    "duc_an",
    "duc_duy",
]


def create_pipeline(
    settings: Settings,
    image_source: str = "auto",
    whisper_model: str | None = None,
) -> Pipeline:
    local = LocalImageProvider(settings.asset_dir)
    gemini = (
        GeminiImageProvider(settings.gemini_api_key, settings.gemini_image_model)
        if settings.gemini_api_key
        else None
    )
    if image_source == "local":
        provider = local
    elif image_source == "gemini":
        if gemini is None:
            raise ValueError("Chưa cấu hình GEMINI_API_KEY.")
        provider = gemini
    else:
        provider = AutoImageProvider(gemini, local)
    return Pipeline(
        settings,
        provider,
        KokoroTTS(kokoro_root=settings.root / "model/Kokoro"),
        FasterWhisperTranscriber(
            whisper_model or settings.whisper_model,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
        ),
        MoviePyRenderer(),
    )


def build_app(
    settings: Settings | None = None,
    pipeline_factory: Callable[[str, str], Any] | None = None,
) -> gr.Blocks:
    settings = settings or Settings.from_env()
    factory = pipeline_factory or (
        lambda source, whisper: create_pipeline(settings, source, whisper)
    )

    def run_video(
        script,
        prompt,
        title,
        description,
        tags,
        voice,
        speed,
        profile,
        source,
        image_count,
        whisper,
        progress=gr.Progress(),
    ):
        try:
            request = VideoRequest(
                script=script,
                image_prompt=prompt,
                title=title,
                description=description,
                tags=tags,
                voice=voice,
                speed=float(speed),
                profile=VideoProfile(profile),
                image_source=source,
                image_count=int(image_count),
                whisper_model=whisper,
            )
            pipeline = factory(source, whisper)
            if pipeline is None:
                return None, None, None, None, "Pipeline test chưa được cấu hình."
            result = pipeline.run(
                request,
                progress=lambda stage, ratio: progress(ratio, desc=stage),
            )
            artifacts = result.artifacts
            return (
                str(artifacts.audio),
                str(artifacts.video),
                str(artifacts.subtitles),
                str(artifacts.video),
                f"Hoàn tất job `{result.job_id}` · ảnh: {result.image_source}",
            )
        except (ValueError, PipelineError) as exc:
            return None, None, None, None, f"Lỗi: {exc}"

    def upload_video(video_path, title, description, tags, privacy, publish_at, confirm):
        if not confirm:
            return "Bạn cần xác nhận trước khi upload."
        if not video_path:
            return "Chưa có video để upload."
        if not settings.youtube_client_secrets:
            return "Chưa cấu hình YOUTUBE_CLIENT_SECRETS."
        try:
            url = YouTubeUploader(
                settings.youtube_client_secrets,
                settings.youtube_token_path,
            ).upload(
                video_path,
                title=title,
                description=description,
                tags=[tag.strip() for tag in tags.split(",") if tag.strip()],
                privacy=privacy,
                publish_at=publish_at.strip() or None,
            )
            return f"Đã upload: {url}"
        except Exception as exc:
            return f"Upload thất bại: {exc}"

    with gr.Blocks(title="Auto Video Creator") as demo:
        gr.Markdown("# Auto Video Creator\nTạo video tiếng Việt hoàn toàn trên máy.")
        video_state = gr.State()
        with gr.Row():
            with gr.Column(scale=2):
                script = gr.Textbox(label="Kịch bản", lines=10)
                prompt = gr.Textbox(label="Mô tả hình ảnh", lines=3)
                title = gr.Textbox(label="Tiêu đề")
                description = gr.Textbox(label="Mô tả YouTube", lines=3)
                tags = gr.Textbox(label="Tags (phân cách bằng dấu phẩy)")
            with gr.Column():
                voice = gr.Dropdown(VOICES, value="diem_trinh", label="Giọng đọc")
                speed = gr.Slider(0.75, 1.25, value=1.0, step=0.01, label="Tốc độ")
                profile = gr.Radio(
                    ["16:9", "9:16"],
                    value="16:9",
                    label="Tỷ lệ video",
                )
                source = gr.Radio(
                    ["auto", "gemini", "local"],
                    value="auto",
                    label="Nguồn ảnh",
                )
                image_count = gr.Slider(1, 12, value=4, step=1, label="Số ảnh")
                whisper = gr.Dropdown(
                    ["tiny", "base", "small", "medium"],
                    value=settings.whisper_model,
                    allow_custom_value=True,
                    label="Whisper model",
                )
                create = gr.Button("Tạo video", variant="primary")
        status = gr.Markdown()
        with gr.Row():
            audio_output = gr.Audio(label="Voiceover")
            video_output = gr.Video(label="Video")
        subtitle_output = gr.File(label="Phụ đề SRT")
        create.click(
            run_video,
            inputs=[
                script,
                prompt,
                title,
                description,
                tags,
                voice,
                speed,
                profile,
                source,
                image_count,
                whisper,
            ],
            outputs=[audio_output, video_output, subtitle_output, video_state, status],
        )
        gr.Markdown("## Upload YouTube (tùy chọn)")
        with gr.Row():
            privacy = gr.Dropdown(
                ["private", "unlisted", "public"],
                value="private",
                label="Quyền riêng tư",
            )
            publish_at = gr.Textbox(
                label="Publish time ISO-8601 (để trống nếu không đặt lịch)"
            )
        confirm = gr.Checkbox(label="Tôi xác nhận upload video này")
        upload = gr.Button("Upload YouTube")
        upload_status = gr.Markdown()
        upload.click(
            upload_video,
            inputs=[
                video_state,
                title,
                description,
                tags,
                privacy,
                publish_at,
                confirm,
            ],
            outputs=upload_status,
        )
    return demo
