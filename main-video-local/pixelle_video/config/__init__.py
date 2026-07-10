# Copyright (C) 2025 AIDC-AI

"""
Pixelle-Video Configuration System (Simplified)
"""
from .schema import PixelleVideoConfig
from .manager import ConfigManager
from .loader import load_config_dict, save_config_dict

# Global singleton instance
config_manager = ConfigManager()

__all__ = [
    "PixelleVideoConfig",
    "ConfigManager",
    "config_manager",
    "load_config_dict",
    "save_config_dict",
]
