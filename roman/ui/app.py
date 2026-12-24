#!/usr/bin/env python3
"""Roman desktop GUI (pywebview + local HTML/JS frontend)."""

import ctypes
import json
import os
import shutil
import sys
import threading
import time
from ctypes import wintypes
from pathlib import Path

from ..config import BASE_DIR, GUI_DIR, log
from .api import Api

ICON_ICO = (BASE_DIR / "assets" / "roman.ico").resolve()
ICON_PNG = (BASE_DIR / "assets" / "roman.png").resolve()
ICON_STAGE = Path(os.environ.get("TEMP", r"D:\data\Temp\opencode")) / "roman_app_icon.ico"


def _webview_available() -> bool:
    try:
        import webview  # noqa: F401

        return True
    except ImportError:
        return False


def _app_icon_path():
    if not ICON_ICO.exists():
        return None
    try:
        ICON_STAGE.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ICON_ICO, ICON_STAGE)
    except Exception:
        pass
    return str(ICON_ICO)


def _ensure_favicon():
    if not ICON_PNG.exists() or not GUI_DIR.exists():
        return
    try:
        from PIL import Image
        import base64
        import io

        img = Image.open(ICON_PNG).convert("RGBA")
        img.thumbnail((256, 256))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        target = GUI_DIR / "favicon.js"
        target.write_text(
            'document.addEventListener("DOMContentLoaded", () => {\n'
            '  const l = document.createElement("link");\n'
            '  l.rel = "icon";\n'
            '  l.type = "image/png";\n'
            f'  l.href = "{uri}";\n'
            '  document.head.appendChild(l);\n'
            '});\n',
            encoding="utf-8",
        )
    except Exception:
        pass


def _apply_winforms_icon():
    if os.name != "nt" or not ICON_ICO.exists():
        return
    try:
        import clr

        clr.AddReference("System.Drawing")
        from System.Drawing import Icon as DotNetIcon

        u = ctypes.windll.user32
        u.SendMessageW.restype = ctypes.c_void_p
        u.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
        u.GetWindowTextLengthW.restype = ctypes.c_int
        u.GetWindowTextW.restype = ctypes.c_int
        EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        target_pid = os.getpid()
        icon = DotNetIcon(str(ICON_ICO))
        ptr = ctypes.c_void_p(icon.Handle.ToInt64())

        def cb(hwnd, lparam):
            if not u.IsWindowVisible(hwnd):
                return True
            n = u.GetWindowTextLengthW(hwnd)
            if n <= 0:
                return True
            buf = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(hwnd, buf, n + 1)
            pid = wintypes.DWORD()
            u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == target_pid and "Roman" in buf.value:
                u.SendMessageW(ctypes.c_void_p(hwnd), 0x0080, ctypes.c_void_p(1), ptr)
                u.SendMessageW(ctypes.c_void_p(hwnd), 0x0080, ctypes.c_void_p(0), ptr)
            return True

        u.EnumWindows(EnumWindowsProc(cb), 0)
    except Exception:
        pass


def main() -> int:
    if not _webview_available():
        print("pywebview is required for the Roman GUI. Install requirements.txt.", file=sys.stderr)
        return 1
    import webview

    if os.name == "nt":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Roman.VideoEditor")
        except Exception:
            pass

    api = Api()
    icon = _app_icon_path()
    _ensure_favicon()
    webview.create_window(
        "Roman — Video Editor",
        url=(GUI_DIR / "index.html").resolve().as_uri(),
        js_api=api,
        width=1440,
        height=940,
        min_size=(1200, 760),
        background_color="#101114",
        confirm_close=True,
    )
    threading.Thread(target=lambda: (time.sleep(1.5), _apply_winforms_icon()), daemon=True).start()
    webview.start(func=_apply_winforms_icon, icon=icon)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
