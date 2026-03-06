#!/usr/bin/env bash
# Run the podcast backend using the venv in the project root (Podcast_Agent/venv).
# Usage: from backend dir: ./run.sh   OR   from project root: aws_transcribe/backend/run.sh
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
VENV_PYTHON="${ROOT_DIR}/venv/bin/python"
if [[ ! -x "$VENV_PYTHON" ]]; then
  echo "Venv not found at $ROOT_DIR/venv. Create it with: python3 -m venv $ROOT_DIR/venv && $ROOT_DIR/venv/bin/pip install -r $SCRIPT_DIR/requirements.txt"
  exit 1
fi
cd "$SCRIPT_DIR"
exec "$VENV_PYTHON" main.py
