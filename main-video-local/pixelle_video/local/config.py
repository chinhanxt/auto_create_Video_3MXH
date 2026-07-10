import os
from dataclasses import dataclass

@dataclass(frozen=True)
class LocalSettings:
    script_api_key: str | None
    image_api_key: str | None
    script_model: str = "gemini-2.5-flash"
    image_model: str = "imagen-3.0-generate-002"  # or gemini-2.5-flash-image as requested in plan

    @classmethod
    def from_env(cls):
        from dotenv import load_dotenv
        from pathlib import Path
        project_root = Path(__file__).resolve().parent.parent.parent
        env_path = project_root / ".env"
        if env_path.exists():
            load_dotenv(dotenv_path=env_path, override=True)
        else:
            load_dotenv(override=True)

        common = os.getenv("GEMINI_API_KEY")
        script_key = os.getenv("GEMINI_SCRIPT_API_KEY") or common
        image_key = os.getenv("GEMINI_IMAGE_API_KEY") or common
        script_model = os.getenv("GEMINI_SCRIPT_MODEL") or "gemini-2.5-flash"
        image_model = os.getenv("GEMINI_IMAGE_MODEL") or "gemini-2.5-flash-image"
        
        return cls(
            script_api_key=script_key if script_key else None,
            image_api_key=image_key if image_key else None,
            script_model=script_model,
            image_model=image_model,
        )

    def public_status(self) -> dict:
        return {
            "script_api_key_configured": bool(self.script_api_key),
            "image_api_key_configured": bool(self.image_api_key),
            "script_model": self.script_model,
            "image_model": self.image_model,
        }
