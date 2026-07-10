#!/bin/bash
# Start Pixelle-Video Web UI

echo "🚀 Starting Pixelle-Video Web UI..."
echo ""

# Start FastAPI
../.venv/bin/uvicorn web.api:app --host 127.0.0.1 --port 8000

