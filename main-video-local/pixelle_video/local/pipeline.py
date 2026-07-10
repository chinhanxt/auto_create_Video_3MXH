import os
import uuid
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, List, Dict, Optional, Callable
from loguru import logger

from pixelle_video.local.models import Scene, LocalVideoRequest, LocalVideoResult
from pixelle_video.local.gemini import GeminiService
from pixelle_video.local.kokoro import KokoroService
from pixelle_video.services.frame_html import HTMLFrameGenerator
from pixelle_video.services.video import VideoService

def simulate_word_timestamps(text: str, duration: float) -> list[dict[str, Any]]:
    words = text.strip().split()
    if not words:
        return []
    word_duration = duration / len(words)
    res = []
    for idx, w in enumerate(words):
        res.append({
            "word": w,
            "start": idx * word_duration,
            "end": (idx + 1) * word_duration
        })
    return res

class LocalVideoPipeline:
    def __init__(
        self,
        gemini: Optional[GeminiService] = None,
        kokoro: Optional[KokoroService] = None,
        frame_generator_factory: Optional[Callable[[str], Any]] = None,
        video_service: Optional[VideoService] = None,
        jobs_dir: Optional[Path] = None
    ):
        self.gemini = gemini or GeminiService()
        self.kokoro = kokoro or KokoroService()
        self.frame_generator_factory = frame_generator_factory or (lambda template: HTMLFrameGenerator(template))
        self.video_service = video_service or VideoService()
        self.jobs_dir = Path(jobs_dir or "outputs/jobs")

    async def run(
        self,
        request: LocalVideoRequest,
        progress: Optional[Callable[[float, str], None]] = None
    ) -> LocalVideoResult:
        
        def update_progress(val: float, status_str: str):
            if progress:
                try:
                    progress(val, status_str)
                except Exception as e:
                    logger.warning(f"Failed to update progress: {e}")
                    
        update_progress(5.0, "Khởi tạo công việc...")
        
        # Generate unique job ID
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        job_id = f"job_{timestamp}_{uuid.uuid4().hex[:6]}"
        job_dir = self.jobs_dir / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Starting local video generation job: {job_id} in {job_dir}")
        
        # Resolve scenes
        if request.scenes:
            scenes = request.scenes
            logger.info("Using manually provided script scenes")
        else:
            update_progress(10.0, "Đang sinh kịch bản qua Gemini...")
            scenes = self.gemini.generate_script(request.topic, request.scene_count)
            
        if not scenes:
            raise ValueError("No scenes found for the video generation job")
            
        update_progress(15.0, f"Đã chuẩn bị {len(scenes)} phân cảnh. Bắt đầu dựng...")
        
        # Initialize Whisper transcriber
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        compute_type = "float16" if device == "cuda" else "int8"
        
        try:
            from auto_video_creator.subtitles import FasterWhisperTranscriber
            transcriber = FasterWhisperTranscriber(
                model_name="base",  # base is lightweight and fast
                device=device,
                compute_type=compute_type
            )
            logger.info(f"Initialized local FasterWhisperTranscriber on {device}")
        except Exception as e:
            logger.warning(f"Failed to initialize Whisper: {e}. Falling back to simulated word timestamps.")
            transcriber = None

        frame_gen = None
        segments = []
        
        try:
            from pixelle_video.utils.template_util import resolve_template_path
            resolved_template = resolve_template_path(request.template)
            frame_gen = self.frame_generator_factory(resolved_template)
            
            for idx, scene in enumerate(scenes):
                scene_dir = job_dir / f"scene_{scene.index}"
                scene_dir.mkdir(parents=True, exist_ok=True)
                
                # 1. Resolve image
                image_path = None
                if request.images and scene.index in request.images:
                    uploaded = request.images[scene.index]
                    if os.path.exists(uploaded):
                        ext = os.path.splitext(uploaded)[1] or ".png"
                        copied_path = scene_dir / f"image_{scene.index}{ext}"
                        shutil.copy2(uploaded, copied_path)
                        image_path = str(copied_path)
                        logger.info(f"Copied uploaded image for scene {scene.index}: {image_path}")
                    else:
                        logger.warning(f"Uploaded image path not found: {uploaded}, falling back to generation")
                
                if not image_path:
                    update_progress(
                        15.0 + (70.0 * idx / len(scenes)),
                        f"Đang sinh ảnh phân cảnh {scene.index}/{len(scenes)}..."
                    )
                    image_path = str(scene_dir / f"image_{scene.index}.png")
                    self.gemini.generate_image(scene.image_prompt, image_path)
                    logger.info(f"Generated image for scene {scene.index} via Gemini: {image_path}")
                
                # 2. Synthesize audio
                update_progress(
                    15.0 + (70.0 * (idx + 0.2) / len(scenes)),
                    f"Đang đọc lời thoại phân cảnh {scene.index}/{len(scenes)}..."
                )
                audio_ext = ".mp3" if request.tts_engine == "edge" else ".wav"
                audio_path = str(scene_dir / f"audio_{scene.index}{audio_ext}")
                
                # Support scene-level voice override for podcasts/dialogues
                voice_id = scene.voice_id if (scene.voice_id and scene.voice_id.strip()) else request.voice
                
                if request.tts_engine == "edge":
                     from pixelle_video.utils.tts_util import edge_tts
                     from pixelle_video.tts_voices import speed_to_rate
                     rate_str = speed_to_rate(request.speed)
                     # Default Vietnamese voices if Kokoro voice was passed
                     if voice_id in ["diem_trinh", "hung_thinh", "mai_linh", "mai_loan", "manh_dung", "my_yen", "ngoc_huyen", "phat_tai", "thanh_dat", "thuc_trinh", "tuan_ngoc"]:
                         # Map male/female Kokoro voices to Edge TTS Vietnamese male/female voices
                         if voice_id in ["hung_thinh", "manh_dung", "phat_tai", "thanh_dat", "tuan_ngoc"]:
                             voice_id = "vi-VN-NamMinhNeural"
                         else:
                             voice_id = "vi-VN-HoaiMyNeural"
                     audio_bytes = await edge_tts(
                         text=scene.narration,
                         voice=voice_id,
                         rate=rate_str
                     )
                     with open(audio_path, "wb") as f:
                         f.write(audio_bytes)
                else:
                     await self.kokoro.synthesize_async(
                         scene.narration,
                         audio_path,
                         voice=voice_id,
                         speed=request.speed
                     )
                 
                # 2.5 Generate word timestamps
                update_progress(
                    15.0 + (70.0 * (idx + 0.4) / len(scenes)),
                    f"Đang phân tích thời gian từ vựng phân cảnh {scene.index}/{len(scenes)}..."
                )
                words = []
                if transcriber:
                    try:
                        words = transcriber.transcribe_words(audio_path)
                        logger.info(f"Whisper transcribed {len(words)} words for scene {scene.index}")
                    except Exception as whisper_err:
                        logger.warning(f"Whisper transcription failed: {whisper_err}. Simulating word timestamps.")
                
                if not words:
                    try:
                        import ffmpeg
                        probe = ffmpeg.probe(audio_path)
                        audio_duration = float(probe['format']['duration'])
                    except Exception:
                        audio_duration = 5.0
                    words = simulate_word_timestamps(scene.narration, audio_duration)
                    logger.info(f"Simulated {len(words)} word timestamps for scene {scene.index}")
                
                # 3 & 4. Render composed frame image and merge into video segment
                update_progress(
                    15.0 + (70.0 * (idx + 0.6) / len(scenes)),
                    f"Đang thiết kế hình ảnh phân cảnh {scene.index}/{len(scenes)}..."
                )
                composed_image_path = str(scene_dir / f"composed_{scene.index}.png")
                title = request.topic or "Phân cảnh"
                await frame_gen.generate_frame(
                    title=title,
                    text=scene.narration,
                    image=image_path,
                    output_path=composed_image_path
                )
                
                update_progress(
                    15.0 + (70.0 * (idx + 0.8) / len(scenes)),
                    f"Đang xuất video phân cảnh {scene.index}/{len(scenes)}..."
                )
                segment_path = str(scene_dir / f"segment_{scene.index}.mp4")
                self.video_service.create_video_from_image(
                    image=composed_image_path,
                    audio=audio_path,
                    output=segment_path,
                    fps=30,
                    duration=scene.duration
                )
                
                segments.append(segment_path)
                logger.info(f"Rendered dynamic segment for scene {scene.index}: {segment_path}")
            
            # Concatenate all segment videos
            update_progress(90.0, "Đang ghép các phân cảnh thành video hoàn chỉnh...")
            final_video_path = str(job_dir / "final_video.mp4")
            self.video_service.concat_videos(
                videos=segments,
                output=final_video_path,
                bgm_path=request.bgm_path,
                bgm_volume=request.bgm_volume
            )
            
            # Write manifest JSON
            manifest_path = str(job_dir / "manifest.json")
            manifest_data = {
                "job_id": job_id,
                "topic": request.topic,
                "voice": request.voice,
                "speed": request.speed,
                "template": request.template,
                "video_path": final_video_path,
                "created_at": datetime.now().isoformat(),
                "scenes": [
                    {
                        "index": s.index,
                        "narration": s.narration,
                        "image_prompt": s.image_prompt,
                        "audio_path": str(job_dir / f"scene_{s.index}" / f"audio_{s.index}{'.mp3' if request.tts_engine == 'edge' else '.wav'}"),
                        "image_path": str(job_dir / f"scene_{s.index}" / f"image_{s.index}.png"),
                        "segment_path": str(job_dir / f"scene_{s.index}" / f"segment_{s.index}.mp4")
                    }
                    for s in scenes
                ]
            }
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump(manifest_data, f, indent=2, ensure_ascii=False)
                
            update_progress(100.0, "Hoàn tất tạo video!")
            return LocalVideoResult(
                video_path=final_video_path,
                job_dir=str(job_dir),
                scenes=scenes,
                manifest_path=manifest_path
            )
            
        except Exception as e:
            logger.exception("Error running local video pipeline")
            raise e
            
        finally:
            if frame_gen and hasattr(frame_gen, "close_browser"):
                try:
                    await frame_gen.close_browser()
                except Exception as ex:
                    logger.warning(f"Error closing browser: {ex}")
