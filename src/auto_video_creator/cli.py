from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

from .config import Settings
from .images import SUPPORTED_IMAGES


def preflight(settings: Settings) -> dict[str, dict[str, Any]]:
    ffmpeg = shutil.which("ffmpeg")
    return {
        "python": {
            "ok": sys.version_info >= (3, 10),
            "detail": sys.version.split()[0],
        },
        "ffmpeg": {"ok": bool(ffmpeg), "detail": ffmpeg or "not found"},
        "assets": {
            "ok": settings.asset_dir.exists()
            and any(
                path.is_file() and path.suffix.lower() in SUPPORTED_IMAGES
                for path in settings.asset_dir.iterdir()
            ),
            "detail": str(settings.asset_dir),
        },
        "gemini": {
            "ok": bool(settings.gemini_api_key),
            "detail": "configured" if settings.gemini_api_key else "not configured",
        },
        "youtube": {
            "ok": bool(
                settings.youtube_client_secrets
                and settings.youtube_client_secrets.exists()
            ),
            "detail": "configured"
            if settings.youtube_client_secrets
            and settings.youtube_client_secrets.exists()
            else "not configured",
        },
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Auto Video Creator")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("preflight", help="Kiểm tra môi trường")
    serve = subparsers.add_parser("serve", help="Khởi động Gradio")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=7860)
    serve.add_argument("--share", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = Settings.from_env()
    if args.command == "preflight":
        report = preflight(settings)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        required_ok = report["python"]["ok"] and report["ffmpeg"]["ok"]
        return 0 if required_ok else 1

    from .app import build_app

    settings.output_dir.mkdir(parents=True, exist_ok=True)
    settings.asset_dir.mkdir(parents=True, exist_ok=True)
    build_app(settings).launch(
        server_name=args.host,
        server_port=args.port,
        share=args.share,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
