#!/bin/bash
set -e
cd "$(dirname "$0")"

PY=""
for cand in python3.13 python3.12 python3.14 python3; do
  if command -v "$cand" >/dev/null 2>&1; then
    VER=$("$cand" -c "import sys; print(int(sys.version_info >= (3, 12)))" 2>/dev/null || echo 0)
    if [ "$VER" = "1" ]; then
      PY="$cand"
      break
    fi
  fi
done

if [ -z "$PY" ]; then
  echo "Python 3.12 or newer was not found."
  echo "Install it from https://www.python.org/downloads/ or run: brew install python@3.13"
  read -r -p "Press Enter to close..." _
  exit 1
fi

echo "Using $PY ($($PY --version))"
if [ ! -d ".venv" ]; then
  "$PY" -m venv .venv
fi
".venv/bin/python" -m pip install --upgrade pip
".venv/bin/python" -m pip install -r requirements.txt

if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then
    echo "Installing ffmpeg with Homebrew..."
    brew install ffmpeg
  else
    echo "ffmpeg was not found. Install Homebrew from https://brew.sh and run: brew install ffmpeg"
  fi
fi

chmod +x setup-mac.command Roman-Mac.command 2>/dev/null || true
echo ""
echo "Setup complete! Double-click Roman-Mac.command to open Roman."
read -r -p "Press Enter to close..." _
