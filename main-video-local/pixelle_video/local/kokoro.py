import os
import asyncio
from typing import Dict, Any, Callable, Optional
from loguru import logger
import soundfile as sf
import numpy as np

class KokoroService:
    def __init__(self, engine_factory: Optional[Callable[[str], Any]] = None):
        self._engines: Dict[str, Any] = {}
        
        if engine_factory is not None:
            self._engine_factory = engine_factory
        else:
            self._engine_factory = self._default_engine_factory

    def _default_engine_factory(self, voice: str) -> Any:
        from kokoro_vietnamese import KokoroVietnamese
        import torch
        
        # Detect device
        env_device = os.getenv("KOKORO_DEVICE")
        if env_device:
            device = env_device
        else:
            device = "cuda" if torch.cuda.is_available() else "cpu"
            
        logger.info(f"Initializing KokoroVietnamese engine for voice '{voice}' on device '{device}'")
        return KokoroVietnamese(voice=voice, device=device)

    def _get_engine(self, voice: str) -> Any:
        if voice not in self._engines:
            self._engines[voice] = self._engine_factory(voice)
        return self._engines[voice]

    def get_device(self, voice: str = "diem_trinh") -> str:
        try:
            engine = self._get_engine(voice)
            return getattr(engine, "device", "unknown")
        except Exception:
            import torch
            return "cuda" if torch.cuda.is_available() else "cpu"

    def synthesize(
        self,
        text: str,
        output_path: str,
        voice: str = "diem_trinh",
        speed: float = 1.0
    ) -> str:
        if not text or not text.strip():
            raise ValueError("Synthesis text cannot be empty")
            
        try:
            logger.info(f"Synthesizing text using Kokoro (voice={voice}, speed={speed}): {text[:50]}...")
            engine = self._get_engine(voice)
            audio, _ = engine.synthesize(text, speed=speed)
            
            if audio is None or len(audio) == 0:
                raise ValueError("Kokoro synthesized empty audio")
                
            # Write mono WAV at 24 kHz
            sf.write(output_path, audio, 24000)
            logger.info(f"Saved synthesized audio to {output_path}")
            return output_path
            
        except Exception as e:
            logger.exception("Failed to synthesize audio using Kokoro")
            raise RuntimeError(f"Kokoro synthesis failed: {e}") from e

    async def synthesize_async(
        self,
        text: str,
        output_path: str,
        voice: str = "diem_trinh",
        speed: float = 1.0
    ) -> str:
        return await asyncio.to_thread(self.synthesize, text, output_path, voice, speed)
