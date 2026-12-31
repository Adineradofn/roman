#!/bin/bash
cd "$(dirname "$0")"
if [ ! -x ".venv/bin/python" ]; then
  echo "Roman is not set up yet. Double-click setup-mac.command first."
  read -r -p "Press Enter to close..." _
  exit 1
fi
exec ".venv/bin/python" scripts/gui_web.py
