# Copyright (C) 2025 AIDC-AI
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#     http://www.apache.org/licenses/LICENSE-2.0

"""
FastAPI Server for local 0đ Video Production (React-like responsive frontend backend)
"""

import os
import uuid
import shutil
import asyncio
from pathlib import Path
from typing import List, Dict, Optional, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from loguru import logger

from pixelle_video.service import PixelleVideoCore
from pixelle_video.local.config import LocalSettings
from pixelle_video.local.models import Scene, LocalVideoRequest, LocalVideoResult
from pixelle_video.local.pipeline import LocalVideoPipeline
from pixelle_video.local.kokoro import KokoroService
from pixelle_video.pipelines.asset_based import AssetBasedPipeline
from pixelle_video.models.progress import ProgressEvent
from pixelle_video.utils.template_util import get_templates_grouped_by_size_and_type


# Global directories creation at import time to prevent StaticFiles errors
Path("temp/uploads").mkdir(parents=True, exist_ok=True)
Path("outputs/temp_previews").mkdir(parents=True, exist_ok=True)

# Global services
pixelle_video: Optional[PixelleVideoCore] = None
tasks_progress: Dict[str, Dict[str, Any]] = {}
tasks_result: Dict[str, str] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    global pixelle_video
    logger.info("Initializing PixelleVideoCore for API Server...")
    pixelle_video = PixelleVideoCore()
    await pixelle_video.initialize()
    logger.info("✅ PixelleVideoCore initialized successfully")
    
    # Create necessary dirs
    Path("temp/uploads").mkdir(parents=True, exist_ok=True)
    Path("outputs/temp_previews").mkdir(parents=True, exist_ok=True)
    
    yield
    
    if pixelle_video:
        logger.info("Cleaning up PixelleVideoCore...")
        try:
            await pixelle_video.cleanup()
        except Exception as e:
            logger.warning(f"Failed to cleanup core: {e}")


app = FastAPI(
    title="Pixelle-Video Local API",
    description="Local API for 0đ Video Production",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Mount static asset folders
app.mount("/docs/images", StaticFiles(directory="docs/images"), name="template_previews")
app.mount("/outputs", StaticFiles(directory="outputs"), name="outputs")
app.mount("/temp/uploads", StaticFiles(directory="temp/uploads"), name="uploads")


# Pydantic models
class ManualSceneItem(BaseModel):
    narration: str
    image_prompt: str
    image_file: Optional[str] = None
    voice_id: Optional[str] = None
    duration: Optional[float] = None


class LocalGenerateRequest(BaseModel):
    mode: str  # "Auto" or "Manual"
    topic: str
    scene_count: int
    scenes: List[ManualSceneItem]
    voice_id: str
    tts_speed: float
    tts_engine: str
    template: str
    bgm_path: Optional[str] = None
    bgm_volume: float = 0.2


class CustomGenerateRequest(BaseModel):
    uploaded_assets: List[str]
    video_title: str
    intent: str
    duration: int
    bgm_path: Optional[str] = None
    bgm_volume: float = 0.2
    voice_id: str
    tts_speed: float
    tts_engine: str
    template: str
    analysis_vlm_model: str


class PreviewTTSRequest(BaseModel):
    tts_engine: str
    voice_id: str
    tts_speed: float



# Helper for updating config.yaml or .env
def update_env_file(key: str, value: str):
    project_root = Path(__file__).resolve().parent.parent
    env_path = project_root / ".env"
    if not env_path.exists():
        env_path.touch()
        
    with open(env_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
        
    updated = False
    new_lines = []
    for line in lines:
        if line.strip().startswith(f"{key}="):
            new_lines.append(f'{key}="{value}"\n')
            updated = True
        else:
            new_lines.append(line)
            
    if not updated:
        new_lines.append(f'{key}="{value}"\n')
        
    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)


# API Endpoints
@app.get("/")
def get_index():
    index_path = Path(__file__).resolve().parent / "static" / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    raise HTTPException(status_code=404, detail="Index HTML not found")


@app.get("/api/templates")
def get_templates():
    try:
        grouped = get_templates_grouped_by_size_and_type("image")
        serializable = {}
        
        # Sort priority for user's templates
        priorities = ["tiktok", "youtube", "instagram", "facebook"]
        
        def get_priority_key(item):
            name = item.display_info.name.lower()
            for idx, prefix in enumerate(priorities):
                if prefix in name:
                    return (0, idx, name)
            return (1, 0, name)
            
        for size, items in grouped.items():
            serializable[size] = []
            sorted_items = sorted(items, key=get_priority_key)
            for item in sorted_items:
                serializable[size].append({
                    "template_path": item.template_path,
                    "name": item.display_info.name.replace(".html", ""),
                    "orientation": item.display_info.orientation
                })
        return serializable
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/bgm")
def get_bgm_list():
    bgm_dir = Path("bgm")
    if not bgm_dir.exists():
        return []
    return [f.name for f in bgm_dir.glob("*") if f.suffix.lower() in [".mp3", ".wav", ".m4a"]]


@app.get("/api/voices")
def get_voices():
    # Return available voices for both engines
    kokoro_voices = {
        "diem_trinh": "Diễm Trinh (Nữ miền Nam)",
        "hung_thinh": "Hưng Thịnh (Nam miền Nam)",
        "mai_linh": "Mai Linh (Nữ miền Bắc)",
        "mai_loan": "Mai Loan (Nữ miền Bắc)",
        "manh_dung": "Mạnh Dũng (Nam miền Bắc)",
        "my_yen": "Mỹ Yến (Nữ miền Trung)",
        "ngoc_huyen": "Ngọc Huyền (Nữ miền Nam)",
        "phat_tai": "Phát Tài (Nam miền Nam)",
        "thanh_dat": "Thành Đạt (Nam miền Bắc)",
        "thuc_trinh": "Thục Trinh (Nữ miền Nam)",
        "tuan_ngoc": "Tuấn Ngọc (Nam miền Bắc)"
    }
    edge_voices = {
        "vi-VN-HoaiMyNeural": "Hoài Mỹ (Nữ Việt Nam)",
        "vi-VN-NamMinhNeural": "Nam Minh (Nam Việt Nam)"
    }
    return {
        "kokoro": [{"id": k, "name": v} for k, v in kokoro_voices.items()],
        "edge": [{"id": k, "name": v} for k, v in edge_voices.items()]
    }


@app.get("/api/vlm-models")
def get_vlm_models():
    if pixelle_video and hasattr(pixelle_video, "api_asset_analysis") and pixelle_video.api_asset_analysis:
        models = pixelle_video.api_asset_analysis.list_models(configured_only=True)
        return [{"id": m["key"], "name": m["display_name"]} for m in models]
    return [{"id": "api/vlm/gemini/gemini-2.5-flash", "name": "gemini-2.5-flash - API Google Gemini (0đ)"}]


@app.get("/api/settings")
def get_settings():
    settings = LocalSettings.from_env()
    
    def mask_key(k: Optional[str]) -> str:
        if not k: return "❌ Chưa cấu hình"
        if len(k) <= 8: return "✅ Đã cấu hình (****)"
        return f"✅ Đã cấu hình ({k[:4]}...{k[-4:]})"
        
    kokoro = KokoroService()
    device = kokoro.get_device()
    device_display = "🟢 CUDA (GPU)" if "cuda" in device.lower() else "🔵 CPU (Fallback)"
    
    return {
        "script_api_key": mask_key(settings.script_api_key),
        "image_api_key": mask_key(settings.image_api_key),
        "script_model": settings.script_model,
        "image_model": settings.image_model,
        "kokoro_device": os.getenv("KOKORO_DEVICE", "cuda"),
        "active_device": device_display
    }


@app.post("/api/settings/device")
def save_device(data: Dict[str, str]):
    device = data.get("device", "cuda")
    if device not in ["cuda", "cpu"]:
        raise HTTPException(status_code=400, detail="Invalid device choice")
    os.environ["KOKORO_DEVICE"] = device
    update_env_file("KOKORO_DEVICE", device)
    return {"message": "Success"}


@app.get("/api/comfyui/settings")
def get_comfyui_settings():
    return {
        "use_local_comfyui": os.getenv("USE_LOCAL_COMFYUI", "false").lower() == "true",
        "comfyui_url": os.getenv("COMFYUI_URL", "http://127.0.0.1:8188")
    }


@app.post("/api/comfyui/settings")
def save_comfyui_settings(data: Dict[str, Any]):
    use_local = str(data.get("use_local_comfyui", "false")).lower()
    url = data.get("comfyui_url", "http://127.0.0.1:8188").strip()
    
    os.environ["USE_LOCAL_COMFYUI"] = use_local
    os.environ["COMFYUI_URL"] = url
    
    update_env_file("USE_LOCAL_COMFYUI", use_local)
    update_env_file("COMFYUI_URL", url)
    return {"message": "Success"}


@app.post("/api/comfyui/test")
async def test_comfyui(data: Dict[str, str]):
    url = data.get("url", "http://127.0.0.1:8188").rstrip('/')
    import httpx
    try:
        async with httpx.AsyncClient() as client:
            res = await client.get(f"{url}/", timeout=2.0)
            if res.status_code == 200:
                return {"connected": True, "message": "Kết nối thành công! ComfyUI đang hoạt động."}
            else:
                return {"connected": False, "message": f"Kết nối thất bại: HTTP {res.status_code}"}
    except Exception as e:
        return {"connected": False, "message": f"Không thể kết nối tới ComfyUI tại {url}. Hãy chắc chắn rằng bạn đã khởi động ComfyUI trước."}


@app.post("/api/tts/preview")
async def get_tts_preview(req: PreviewTTSRequest):
    temp_dir = Path("outputs/temp_previews")
    temp_dir.mkdir(parents=True, exist_ok=True)
    
    safe_voice = req.voice_id.replace(":", "_").replace("-", "_")
    filename = f"preview_{req.tts_engine}_{safe_voice}_{req.tts_speed:.1f}.wav"
    audio_path = temp_dir / filename
    
    if audio_path.exists():
        return {"audio_url": f"/outputs/temp_previews/{filename}"}
        
    sample_text = "Chào bạn, đây là giọng đọc thử nghiệm trên hệ thống sản xuất video tự động."
    
    try:
        if req.tts_engine == "kokoro":
            kokoro = KokoroService()
            kokoro.synthesize(sample_text, str(audio_path), voice=req.voice_id, speed=req.tts_speed)
        else:
            from pixelle_video.utils.tts_util import edge_tts
            pct = int((req.tts_speed - 1.0) * 100)
            rate_str = f"{pct:+d}%" if pct != 0 else "+0%"
            audio_bytes = await edge_tts(
                text=sample_text,
                voice=req.voice_id,
                rate=rate_str
            )
            with open(audio_path, "wb") as f:
                f.write(audio_bytes)
            
        return {"audio_url": f"/outputs/temp_previews/{filename}"}
    except Exception as e:
        logger.error(f"Failed to generate TTS preview: {e}")
        raise HTTPException(status_code=500, detail=f"TTS error: {str(e)}")


@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    temp_dir = Path("temp/uploads")
    temp_dir.mkdir(parents=True, exist_ok=True)
    
    # Save file with unique name
    unique_name = f"{uuid.uuid4().hex}_{file.filename}"
    file_path = temp_dir / unique_name
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    return {"filename": unique_name, "filepath": str(file_path.absolute())}


# Document text extraction helpers (docx and txt)
def extract_docx_text(file_path: Path) -> str:
    import zipfile
    import xml.etree.ElementTree as ET
    try:
        with zipfile.ZipFile(file_path) as docx:
            xml_content = docx.read('word/document.xml')
            root = ET.fromstring(xml_content)
            ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
            paragraphs = []
            for para in root.findall('.//w:p', ns):
                text_parts = []
                for run in para.findall('.//w:t', ns):
                    if run.text:
                        text_parts.append(run.text)
                if text_parts:
                    paragraphs.append("".join(text_parts))
            return "\n".join(paragraphs)
    except Exception as e:
        logger.error(f"Failed to extract docx text: {e}")
        return ""


def extract_txt_text(file_path: Path) -> str:
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception as e:
        logger.error(f"Failed to read txt text: {e}")
        return ""


@app.post("/api/parse-document")
async def parse_document(file: UploadFile = File(...)):
    suffix = Path(file.filename).suffix.lower()
    temp_dir = Path("temp/uploads")
    temp_dir.mkdir(parents=True, exist_ok=True)
    temp_path = temp_dir / f"doc_{uuid.uuid4().hex}{suffix}"
    
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    text = ""
    if suffix == ".docx":
        text = extract_docx_text(temp_path)
    elif suffix in [".txt", ".log", ".md"]:
        text = extract_txt_text(temp_path)
    else:
        if temp_path.exists():
            temp_path.unlink()
        raise HTTPException(status_code=400, detail="Chỉ hỗ trợ định dạng tệp .docx hoặc .txt")
        
    if temp_path.exists():
        temp_path.unlink()
        
    return {"text": text}


@app.post("/api/generate/local-script")
def generate_local_script(data: Dict[str, Any]):
    topic = data.get("topic", "")
    scene_count = data.get("scene_count", 5)
    style = data.get("style")
    tone = data.get("tone")
    character_details = data.get("character_details")
    custom_prompt = data.get("custom_prompt")
    voice_options = data.get("voice_options")
    imported_text = data.get("imported_text")
    scene_duration = data.get("scene_duration")
    
    if not topic.strip() and not (imported_text and imported_text.strip()):
        raise HTTPException(status_code=400, detail="Chủ đề hoặc kịch bản nhập vào trống")
        
    try:
        from pixelle_video.local.gemini import GeminiService
        gemini = GeminiService()
        scenes = gemini.generate_script(
            topic=topic,
            scene_count=scene_count,
            style=style,
            tone=tone,
            character_details=character_details,
            custom_prompt=custom_prompt,
            voice_options=voice_options,
            imported_text=imported_text,
            scene_duration=scene_duration
        )
        
        return [
            {
                "narration": s.narration, 
                "image_prompt": s.image_prompt, 
                "image_file": None,
                "voice_id": s.voice_id,
                "duration": s.duration
            }
            for s in scenes
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Background production runner for local pipeline
async def run_local_pipeline_task(task_id: str, req_data: LocalGenerateRequest):
    try:
        # Prepare request
        scenes = []
        images_dict = {}
        for idx, s in enumerate(req_data.scenes):
            scenes.append(Scene(
                index=idx + 1,
                narration=s.narration,
                image_prompt=s.image_prompt,
                voice_id=s.voice_id,
                duration=s.duration
            ))
            if s.image_file:
                # Resolve full path of uploaded file
                full_upload_path = Path("temp/uploads") / s.image_file
                if full_upload_path.exists():
                    images_dict[idx + 1] = str(full_upload_path.absolute())
                    
        req = LocalVideoRequest(
            topic=req_data.topic if req_data.mode == "Auto" else "",
            scenes=scenes if req_data.mode == "Manual" else None,
            images=images_dict if req_data.mode == "Manual" else None,
            voice=req_data.voice_id,
            speed=req_data.tts_speed,
            template=req_data.template,
            scene_count=req_data.scene_count if req_data.mode == "Auto" else len(scenes),
            bgm_path=req_data.bgm_path,
            bgm_volume=req_data.bgm_volume,
            tts_engine=req_data.tts_engine
        )
        
        pipeline = LocalVideoPipeline()
        
        def progress_cb(event: LocalVideoResult):
            tasks_progress[task_id]["progress"] = event.progress
            tasks_progress[task_id]["message"] = event.message
            
        result = await pipeline.run(req, progress=progress_cb)
        
        # Save relative URL of output file
        # result.video_path is absolute, resolve relative path from root
        rel_video = Path(result.video_path).resolve().relative_to(Path(".").absolute())
        tasks_progress[task_id]["progress"] = 1.0
        tasks_progress[task_id]["message"] = "🎉 Dựng video hoàn thành!"
        tasks_progress[task_id]["completed"] = True
        tasks_result[task_id] = f"/{rel_video}"
        
    except Exception as e:
        logger.exception(f"Local pipeline failed for task {task_id}")
        tasks_progress[task_id]["error"] = str(e)
        tasks_progress[task_id]["completed"] = True


# Background production runner for custom assets pipeline
async def run_custom_pipeline_task(task_id: str, req_data: CustomGenerateRequest):
    try:
        # Resolve full path of assets
        asset_paths = []
        for asset_name in req_data.uploaded_assets:
            full_path = Path("temp/uploads") / asset_name
            if full_path.exists():
                asset_paths.append(str(full_path.absolute()))
                
        if not asset_paths:
            raise ValueError("Không tìm thấy tệp tài nguyên đã tải lên")
            
        pipeline = AssetBasedPipeline(pixelle_video)
        
        def progress_cb(event: ProgressEvent):
            if event.event_type == "analyzing_assets":
                message = "🔍 Đang phân tích các tài nguyên đã tải lên..."
            elif event.event_type == "analyzing_asset":
                message = f"🔍 Đang phân tích ({event.frame_current}/{event.frame_total}): {event.extra_info or ''}"
            elif event.event_type == "generating_script":
                message = "✍️ Trí tuệ nhân tạo Gemini đang viết kịch bản thoại..."
            elif event.event_type == "frame_step":
                message = f"⚡ Đang dựng phân cảnh {event.frame_current}/{event.frame_total} (Bước {event.step})"
            elif event.event_type == "concatenating":
                message = "🎬 Đang ghép các cảnh và chèn nhạc nền..."
            elif event.event_type == "completed":
                message = "✅ Hoàn thành dựng video!"
            else:
                message = f"Đang xử lý: {event.event_type}"
                
            tasks_progress[task_id]["progress"] = min(float(event.progress), 0.99)
            tasks_progress[task_id]["message"] = message
            
        ctx = await pipeline(
            assets=asset_paths,
            video_title=req_data.video_title,
            intent=req_data.intent,
            duration=req_data.duration,
            source="api",
            analysis_vlm_model=req_data.analysis_vlm_model,
            bgm_path=req_data.bgm_path,
            bgm_volume=req_data.bgm_volume,
            bgm_mode="loop",
            voice_id=req_data.voice_id,
            tts_speed=req_data.tts_speed,
            tts_engine=req_data.tts_engine,
            template=req_data.template,
            progress_callback=progress_cb
        )
        
        # Resolve output video file path
        rel_video = Path(ctx.final_video_path).relative_to(Path(".").absolute())
        tasks_progress[task_id]["progress"] = 1.0
        tasks_progress[task_id]["message"] = "🎉 Dựng video hoàn thành!"
        tasks_progress[task_id]["completed"] = True
        tasks_result[task_id] = f"/{rel_video}"
        
    except Exception as e:
        logger.exception(f"Custom pipeline failed for task {task_id}")
        tasks_progress[task_id]["error"] = str(e)
        tasks_progress[task_id]["completed"] = True


@app.post("/api/generate/local")
def generate_local(req: LocalGenerateRequest, background_tasks: BackgroundTasks):
    task_id = str(uuid.uuid4())
    tasks_progress[task_id] = {
        "progress": 0.0,
        "message": "🚀 Đang khởi tạo tiến trình dựng video...",
        "completed": False,
        "error": None
    }
    
    background_tasks.add_task(run_local_pipeline_task, task_id, req)
    return {"task_id": task_id}


@app.post("/api/generate/custom")
def generate_custom(req: CustomGenerateRequest, background_tasks: BackgroundTasks):
    task_id = str(uuid.uuid4())
    tasks_progress[task_id] = {
        "progress": 0.0,
        "message": "🚀 Đang khởi tạo tiến trình dựng video...",
        "completed": False,
        "error": None
    }
    
    background_tasks.add_task(run_custom_pipeline_task, task_id, req)
    return {"task_id": task_id}





@app.get("/api/tasks/{task_id}/progress")
def get_task_progress(task_id: str):
    progress = tasks_progress.get(task_id)
    if not progress:
        raise HTTPException(status_code=404, detail="Task not found")
        
    result_url = tasks_result.get(task_id)
    return {
        "progress": progress["progress"],
        "message": progress["message"],
        "completed": progress["completed"],
        "error": progress["error"],
        "video_url": result_url
    }


# --- System dependencies check & installers ---

@app.get("/api/system/check-gpu")
def check_gpu():
    import torch
    cuda_available = torch.cuda.is_available()
    device_name = torch.cuda.get_device_name(0) if cuda_available else "CPU Only"
    return {
        "cuda_available": cuda_available,
        "device_name": device_name,
        "device_count": torch.cuda.device_count() if cuda_available else 0
    }


@app.get("/api/system/check-assets")
def check_assets():
    project_root = Path(__file__).resolve().parent.parent.parent
    comfyui_exists = (project_root / "model" / "ComfyUI" / "main.py").exists() or Path("model/ComfyUI/main.py").exists()
    
    kokoro_installed = False
    try:
        import kokoro_vietnamese
        kokoro_installed = True
    except ImportError:
        pass
        
    playwright_installed = False
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            import os
            playwright_installed = os.path.exists(p.chromium.executable_path)
    except Exception:
        pass
        
    return {
        "comfyui": comfyui_exists,
        "kokoro": kokoro_installed,
        "playwright": playwright_installed
    }


async def clone_comfyui_task(task_id: str):
    try:
        tasks_progress[task_id] = {"progress": 0.1, "message": "Đang chuẩn bị tải ComfyUI...", "completed": False, "error": None}
        project_root = Path(__file__).resolve().parent.parent.parent
        dest_dir = project_root / "model" / "ComfyUI"
        
        if dest_dir.exists() and (dest_dir / "main.py").exists():
            tasks_progress[task_id] = {"progress": 1.0, "message": "ComfyUI đã được cài đặt sẵn!", "completed": True, "error": None}
            return
            
        dest_dir.parent.mkdir(parents=True, exist_ok=True)
        
        tasks_progress[task_id] = {"progress": 0.3, "message": "Đang chạy lệnh Git clone ComfyUI từ Github...", "completed": False, "error": None}
        proc = await asyncio.create_subprocess_exec(
            "git", "clone", "https://github.com/comfyanonymous/ComfyUI.git", str(dest_dir),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()
        if proc.returncode == 0:
            tasks_progress[task_id] = {"progress": 1.0, "message": "Tải ComfyUI thành công! Hãy chạy ComfyUI bằng make run-comfy.", "completed": True, "error": None}
        else:
            err_msg = stderr.decode() if stderr else "Lỗi không xác định"
            tasks_progress[task_id] = {"progress": 1.0, "message": f"Lỗi Git clone: {err_msg}", "completed": True, "error": err_msg}
    except Exception as e:
        tasks_progress[task_id] = {"progress": 1.0, "message": f"Thất bại: {str(e)}", "completed": True, "error": str(e)}


async def install_kokoro_task(task_id: str):
    try:
        import sys
        tasks_progress[task_id] = {"progress": 0.2, "message": "Đang cài đặt thư viện kokoro-vietnamese...", "completed": False, "error": None}
        proc = await asyncio.create_subprocess_exec(
            sys.executable, "-m", "pip", "install", "kokoro-vietnamese",
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()
        if proc.returncode != 0:
            err_msg = stderr.decode() if stderr else "Lỗi pip install"
            tasks_progress[task_id] = {"progress": 1.0, "message": f"Thất bại khi cài thư viện: {err_msg}", "completed": True, "error": err_msg}
            return
            
        tasks_progress[task_id] = {"progress": 0.6, "message": "Đang tải xuống model weights Kokoro Vietnamese từ Hugging Face (khoảng 300MB)...", "completed": False, "error": None}
        proc = await asyncio.create_subprocess_exec(
            sys.executable, "-c", "from kokoro_vietnamese import KokoroVietnamese; KokoroVietnamese(voice='diem_trinh')",
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()
        if proc.returncode == 0:
            tasks_progress[task_id] = {"progress": 1.0, "message": "Cài đặt Kokoro Vietnamese và tải model weights thành công!", "completed": True, "error": None}
        else:
            err_msg = stderr.decode() if stderr else "Lỗi tải weights"
            tasks_progress[task_id] = {"progress": 1.0, "message": f"Lỗi tải weights từ HuggingFace: {err_msg}", "completed": True, "error": err_msg}
    except Exception as e:
        tasks_progress[task_id] = {"progress": 1.0, "message": f"Thất bại: {str(e)}", "completed": True, "error": str(e)}


async def install_playwright_task(task_id: str):
    try:
        import sys
        tasks_progress[task_id] = {"progress": 0.2, "message": "Đang chạy lệnh playwright install chromium...", "completed": False, "error": None}
        proc = await asyncio.create_subprocess_exec(
            sys.executable, "-m", "playwright", "install", "chromium",
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()
        if proc.returncode == 0:
            tasks_progress[task_id] = {"progress": 1.0, "message": "Cài đặt trình duyệt Playwright Chromium thành công!", "completed": True, "error": None}
        else:
            err_msg = stderr.decode() if stderr else "Lỗi playwright install"
            tasks_progress[task_id] = {"progress": 1.0, "message": f"Lỗi cài đặt Playwright: {err_msg}", "completed": True, "error": err_msg}
    except Exception as e:
        tasks_progress[task_id] = {"progress": 1.0, "message": f"Thất bại: {str(e)}", "completed": True, "error": str(e)}


@app.post("/api/system/download/comfyui")
def download_comfyui(background_tasks: BackgroundTasks):
    task_id = str(uuid.uuid4())
    tasks_progress[task_id] = {"progress": 0.0, "message": "Bắt đầu tải ComfyUI...", "completed": False, "error": None}
    background_tasks.add_task(clone_comfyui_task, task_id)
    return {"task_id": task_id}


@app.post("/api/system/download/kokoro")
def download_kokoro(background_tasks: BackgroundTasks):
    task_id = str(uuid.uuid4())
    tasks_progress[task_id] = {"progress": 0.0, "message": "Bắt đầu tải Kokoro...", "completed": False, "error": None}
    background_tasks.add_task(install_kokoro_task, task_id)
    return {"task_id": task_id}


@app.post("/api/system/download/playwright")
def download_playwright(background_tasks: BackgroundTasks):
    task_id = str(uuid.uuid4())
    tasks_progress[task_id] = {"progress": 0.0, "message": "Bắt đầu tải Playwright...", "completed": False, "error": None}
    background_tasks.add_task(install_playwright_task, task_id)
    return {"task_id": task_id}


@app.post("/api/system/start-comfyui")
async def start_comfyui():
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 8188))
        s.close()
        is_running = False
    except socket.error:
        is_running = True
        
    if is_running:
        return {"status": "already_running", "message": "ComfyUI đang chạy sẵn rồi!"}
        
    project_root = Path(__file__).resolve().parent.parent.parent
    comfy_dir = project_root / "model" / "ComfyUI"
    main_py = comfy_dir / "main.py"
    
    if not main_py.exists():
        raise HTTPException(status_code=400, detail="Không tìm thấy thư mục ComfyUI. Hãy tải ComfyUI trước.")
        
    import sys
    import subprocess
    subprocess.Popen(
        [sys.executable, str(main_py), "--listen", "127.0.0.1"],
        cwd=str(comfy_dir),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True
    )
    return {"status": "success", "message": "Đang khởi động ComfyUI cục bộ..."}


@app.get("/api/system/check-comfyui-running")
def check_comfyui_running():
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.0)
    try:
        s.connect(("127.0.0.1", 8188))
        s.close()
        return {"running": True}
    except Exception:
        return {"running": False}
