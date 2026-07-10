import os
import json
import re
import io
from typing import List, Optional, Any
from loguru import logger
from PIL import Image

from google.genai import Client

from pixelle_video.local.models import Scene
from pixelle_video.local.config import LocalSettings

class GeminiUnavailable(Exception):
    """Exception raised when Gemini service is unavailable or misconfigured."""
    pass

class GeminiService:
    def __init__(
        self,
        script_client: Optional[Client] = None,
        image_client: Optional[Client] = None,
        settings: Optional[LocalSettings] = None
    ):
        self.settings = settings or LocalSettings.from_env()
        
        if script_client is not None:
            self.script_client = script_client
        elif self.settings.script_api_key:
            self.script_client = Client(api_key=self.settings.script_api_key)
        else:
            self.script_client = None
            
        if image_client is not None:
            self.image_client = image_client
        elif self.settings.image_api_key:
            self.image_client = Client(api_key=self.settings.image_api_key)
        else:
            self.image_client = None

    def generate_script(
        self, 
        topic: str, 
        scene_count: int = 5,
        style: Optional[str] = None,
        tone: Optional[str] = None,
        character_details: Optional[str] = None,
        custom_prompt: Optional[str] = None,
        voice_options: Optional[List[str]] = None,
        imported_text: Optional[str] = None,
        scene_duration: Optional[float] = None
    ) -> List[Scene]:
        if not self.script_client:
            raise GeminiUnavailable("Gemini API key for script generation is not configured.")
            
        system_instruction = (
            "You are an expert video producer and copywriter.\n"
            "Generate a storyboard script structured in scenes.\n"
            "For each scene, you must provide:\n"
            "1. 'index': an integer representing the scene order (1-based, e.g. 1, 2, 3...).\n"
            "2. 'narration': a short narration text in Vietnamese suitable for text-to-speech.\n"
            "3. 'image_prompt': a detailed description in English of the visual scene to be generated (suitable for text-to-image prompts, around 20-50 words).\n"
            "4. 'voice_id': (Optional/Recommended for Dialogue/Podcast) a string matching one of the available voices to read this narration.\n"
            "5. 'duration': (Optional) the duration in seconds to display this scene.\n\n"
        )
        
        prompt_parts = []
        if imported_text and imported_text.strip():
            prompt_parts.append(
                f"Analyze the following raw script/text and structure it into exactly {scene_count} scenes. "
                f"Ensure the narrations capture the essence of the original text.\n"
                f"Raw Script:\n\"\"\"\n{imported_text}\n\"\"\"\n"
            )
        else:
            prompt_parts.append(f"Generate a storyboard script of exactly {scene_count} scenes for a short video about '{topic}'.\n")

        if style:
            prompt_parts.append(f"Style/Format of the script: {style}.\n")
        if tone:
            prompt_parts.append(f"Tone of the script: {tone}.\n")
        if character_details:
            prompt_parts.append(
                f"Dialogue/Podcast characters: {character_details}. "
                f"If characters are speaking, assign their dialogue to 'narration' and assign their designated voice ID to 'voice_id'.\n"
            )
        if voice_options:
            prompt_parts.append(f"Available voice IDs you can choose from (use exactly these names): {', '.join(voice_options)}.\n")
        if scene_duration:
            prompt_parts.append(f"Set the default 'duration' of each scene to {scene_duration} seconds.\n")
        if custom_prompt:
            prompt_parts.append(f"Additional instructions: {custom_prompt}\n")

        prompt_parts.append(
            "\nOutput MUST be a raw JSON array matching this structure:\n"
            "[\n"
            "  {\n"
            "    \"index\": 1,\n"
            "    \"narration\": \"Narration in Vietnamese...\",\n"
            "    \"image_prompt\": \"Detailed image description in English...\",\n"
            "    \"voice_id\": \"voice_name_here\",\n"
            "    \"duration\": 5.0\n"
            "  }\n"
            "]\n"
            "Do not include any conversational text or markdown wrappers except the raw JSON array."
        )

        full_prompt = system_instruction + "\n" + "".join(prompt_parts)
        
        try:
            response = self.script_client.models.generate_content(
                model=self.settings.script_model,
                contents=full_prompt,
            )
            if not response.text:
                raise GeminiUnavailable("Received empty response from Gemini API.")
                
            clean_text = self._clean_json(response.text)
            data = json.loads(clean_text)
            
            if not isinstance(data, list):
                raise ValueError("Response JSON is not a list")
                
            scenes = []
            for item in data:
                index = int(item.get("index", 1))
                narration = str(item.get("narration", "")).strip()
                image_prompt = str(item.get("image_prompt", "")).strip()
                v_id = item.get("voice_id")
                if v_id:
                    v_id = str(v_id).strip()
                dur = item.get("duration")
                if dur is not None:
                    try:
                        dur = float(dur)
                    except ValueError:
                        dur = None
                
                scenes.append(Scene(
                    index=index, 
                    narration=narration, 
                    image_prompt=image_prompt,
                    voice_id=v_id,
                    duration=dur
                ))
                
            scenes.sort(key=lambda s: s.index)
            return scenes
            
        except Exception as e:
            logger.exception("Failed to generate script via Gemini")
            raise GeminiUnavailable(f"Gemini script generation failed: {type(e).__name__}: {e}") from None

    def generate_image(self, prompt: str, output_path: str) -> str:
        # Check if local ComfyUI should be used first (0đ native local high-quality option)
        if os.getenv("USE_LOCAL_COMFYUI", "false").lower() == "true":
            logger.info("🎨 USE_LOCAL_COMFYUI is enabled. Trying local ComfyUI...")
            try:
                import concurrent.futures
                import urllib.parse
                import requests
                import asyncio
                from pathlib import Path
                from comfykit import ComfyKit
                
                comfyui_url = os.getenv("COMFYUI_URL", "http://127.0.0.1:8188").rstrip('/')
                
                # Dynamically locate image workflow file
                workflow_path = "workflows/selfhost/image_flux.json"
                if not Path(workflow_path).exists():
                    workflow_path = "workflows/selfhost/image_nano_banana.json"
                if not Path(workflow_path).exists():
                    possible = list(Path("workflows/selfhost").glob("image_*.json"))
                    if possible:
                        workflow_path = str(possible[0])
                
                logger.info(f"Executing ComfyUI local workflow: {workflow_path} via URL: {comfyui_url}")
                kit = ComfyKit(comfyui_url=comfyui_url)
                
                async def do_execute():
                    # Substitute parameters
                    params = {
                        "prompt": prompt,
                        "width": 1080,
                        "height": 1920
                    }
                    result = await kit.execute(workflow_path, params)
                    if result.status != "completed":
                        raise RuntimeError(result.msg or "ComfyUI execution failed")
                    if not result.images:
                        raise RuntimeError("ComfyUI workflow returned no images")
                    return result.images[0]
                
                # Execute inside ThreadPoolExecutor to prevent "event loop already running" issues in asyncio
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    image_url = executor.submit(asyncio.run, do_execute()).result()
                
                if not image_url.startswith("http"):
                    image_url = f"{comfyui_url}/view?filename={urllib.parse.quote(image_url)}"
                
                logger.info(f"Downloading generated image from ComfyUI: {image_url}")
                res = requests.get(image_url, timeout=60)
                if res.status_code == 200:
                    with open(output_path, "wb") as f:
                        f.write(res.content)
                    logger.success(f"✅ Image generated successfully using local ComfyUI: {output_path}")
                    return output_path
                else:
                    raise RuntimeError(f"Failed to download image from ComfyUI. HTTP status: {res.status_code}")
            except Exception as comfy_err:
                logger.warning(f"⚠️ Local ComfyUI image generation failed: {comfy_err}. Falling back to Cloud/Online APIs...")

        if not self.image_client:
            raise GeminiUnavailable("Gemini API key for image generation is not configured.")
            
        try:
            response = self.image_client.models.generate_images(
                model=self.settings.image_model,
                prompt=prompt,
            )
            
            if not response.generated_images:
                raise GeminiUnavailable("No images returned from Gemini API.")
                
            img_obj = response.generated_images[0]
            if not img_obj.image or not img_obj.image.image_bytes:
                raise GeminiUnavailable("Returned image object contains no image bytes.")
                
            image_bytes = img_obj.image.image_bytes
            
            # Pillow verification
            img = Image.open(io.BytesIO(image_bytes))
            img.verify()
            
            with open(output_path, "wb") as f:
                f.write(image_bytes)
                
            return output_path
            
        except Exception as e:
            logger.warning(f"Gemini image generation failed ({type(e).__name__}): {e}. Falling back to Pollinations.ai...")
            try:
                import urllib.parse
                import requests
                
                # Clean and encode prompt for URL
                encoded_prompt = urllib.parse.quote(prompt)
                # Use Pollinations AI free image generator (default size is much faster and prevents timeouts)
                url = f"https://image.pollinations.ai/p/{encoded_prompt}?nologo=true"
                
                response = requests.get(url, timeout=45)
                if response.status_code == 200:
                    with open(output_path, "wb") as f:
                        f.write(response.content)
                    logger.info(f"Successfully generated image via Pollinations.ai fallback for prompt: {prompt}")
                    return output_path
                else:
                    raise RuntimeError(f"Pollinations.ai returned status code {response.status_code}")
            except Exception as fallback_err:
                logger.warning(f"Fallback image generation also failed: {fallback_err}. Creating a slate placeholder image to prevent crash.")
                try:
                    from PIL import Image
                    # Create a beautiful dark slate background to keep the video layout neat
                    img = Image.new('RGB', (1080, 1920), color='#1e293b')
                    img.save(output_path)
                    logger.info("Successfully created PIL placeholder image.")
                    return output_path
                except Exception as pil_err:
                    logger.exception("Failed to create placeholder image")
                    raise GeminiUnavailable(
                        f"Image generation failed on all pipelines: {e}. "
                        f"Fallback failed: {fallback_err}. PIL failed: {pil_err}"
                    ) from None

    def _clean_json(self, text: str) -> str:
        text = text.strip()
        start = text.find('[')
        end = text.rfind(']')
        if start != -1 and end != -1 and end > start:
            return text[start:end+1]
        
        text = re.sub(r"^```(?:json)?", "", text, flags=re.IGNORECASE)
        text = re.sub(r"```$", "", text, flags=re.IGNORECASE)
        return text.strip()


