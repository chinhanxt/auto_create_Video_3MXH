from __future__ import annotations

import subprocess
from pathlib import Path

from .models import VideoProfile


def allocate_durations(total_duration: float, image_count: int) -> list[float]:
    if total_duration <= 0:
        raise ValueError("Thời lượng audio phải lớn hơn 0.")
    if image_count <= 0:
        raise ValueError("Cần ít nhất một ảnh.")
    base = total_duration / image_count
    durations = [base] * image_count
    durations[-1] = total_duration - sum(durations[:-1])
    return durations


def _cover(clip, size: tuple[int, int]):
    width, height = size
    source_ratio = clip.w / clip.h
    target_ratio = width / height
    resized = clip.resized(height=height) if source_ratio >= target_ratio else clip.resized(width=width)
    return resized.cropped(
        x_center=resized.w / 2,
        y_center=resized.h / 2,
        width=width,
        height=height,
    )


class MoviePyRenderer:
    def __init__(
        self,
        *,
        ffmpeg: str = "ffmpeg",
        fps: int = 30,
        test_size: tuple[int, int] | None = None,
    ) -> None:
        self.ffmpeg = ffmpeg
        self.fps = fps
        self.test_size = test_size

    def render(
        self,
        images: list[Path] | tuple[Path, ...],
        audio: str | Path,
        subtitles: str | Path,
        output: str | Path,
        profile: VideoProfile | str,
    ) -> Path:
        from moviepy import AudioFileClip, CompositeVideoClip, ImageClip, concatenate_videoclips

        if not images:
            raise ValueError("Cần ít nhất một ảnh để render.")
        selected_profile = (
            profile if isinstance(profile, VideoProfile) else VideoProfile(profile)
        )
        size = self.test_size or selected_profile.size
        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        intermediate = output_path.with_name(f"{output_path.stem}.silent-subtitle.mp4")

        audio_clip = AudioFileClip(str(audio))
        image_clips = []
        video = final = None
        try:
            durations = allocate_durations(audio_clip.duration, len(images))
            for path, duration in zip(images, durations, strict=True):
                base = _cover(ImageClip(str(path)).with_duration(duration), size)
                zoomed = base.resized(lambda t, d=duration: 1.0 + 0.025 * min(t / d, 1.0))
                image_clips.append(
                    CompositeVideoClip(
                        [zoomed.with_position(("center", "center"))],
                        size=size,
                    ).with_duration(duration)
                )
            video = concatenate_videoclips(image_clips, method="compose")
            final = video.with_audio(audio_clip)
            final.write_videofile(
                str(intermediate),
                fps=self.fps,
                codec="libx264",
                audio_codec="aac",
                preset="ultrafast" if self.test_size else "medium",
                logger=None,
                pixel_format="yuv420p",
            )
            subtitle_path = str(Path(subtitles).resolve()).replace("\\", "/").replace("'", r"\'")
            font_size = 20 if self.test_size else (52 if selected_profile is VideoProfile.LANDSCAPE else 44)
            filter_value = (
                f"subtitles=filename='{subtitle_path}':"
                f"force_style='FontSize={font_size},Alignment=2,MarginV=48,"
                "Outline=2,Shadow=1'"
            )
            subprocess.run(
                [
                    self.ffmpeg,
                    "-y",
                    "-i",
                    str(intermediate),
                    "-vf",
                    filter_value,
                    "-c:v",
                    "libx264",
                    "-preset",
                    "ultrafast" if self.test_size else "medium",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "copy",
                    str(output_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"FFmpeg render thất bại: {exc.stderr[-1000:]}") from exc
        finally:
            if final is not None:
                final.close()
            if video is not None:
                video.close()
            for clip in image_clips:
                clip.close()
            audio_clip.close()
            intermediate.unlink(missing_ok=True)
        return output_path
