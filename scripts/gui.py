#!/usr/bin/env python3
"""Roman desktop GUI (Tkinter) styled per stitch_markdown_design_blueprint."""

import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

try:
    import runtime
except Exception:
    from scripts import runtime

try:
    from fetch import BASE_DIR, READY_DIR, RAW_DIR, VIDEOS_DIR, STATE_FILE, load_state
except Exception:
    from scripts.fetch import BASE_DIR, READY_DIR, RAW_DIR, VIDEOS_DIR, STATE_FILE, load_state

SCRIPTS_DIR = BASE_DIR / "scripts"
CONFIG_FILE = BASE_DIR / "config" / "config.json"
MANUAL_URLS_FILE = BASE_DIR / "config" / "manual_urls.txt"
PY = BASE_DIR / ".venv" / "Scripts" / "python.exe"
PIPELINE_LOG = BASE_DIR / "logs" / "pipeline.log"
APP_LOG_FILE = BASE_DIR / "logs" / "roman_app.log"
FINAL_DIR = VIDEOS_DIR / "final"
WHISPER_CACHE = runtime.whisper_home()
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

if os.name == "nt":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Roman.ClipPipeline")
    except Exception:
        pass

THEMES = {
    "dark": {
        "bg": "#101114", "surface": "#191B20", "surface2": "#22252B", "text": "#F2F2F2",
        "muted": "#A0A4AB", "border": "#2C3038", "border_strong": "#3F4550",
        "primary": "#FCEE0A", "on_primary": "#101114", "secondary": "#00D9E8", "on_secondary": "#101114",
        "success": "#22C55E", "warning": "#F59E0B", "error": "#FF5449",
        "entry_bg": "#191B20", "entry_fg": "#F2F2F2", "sel_bg": "#3A3600", "sel_fg": "#F2F2F2",
        "log_bg": "#101114", "log_fg": "#F2F2F2",
    },
    "light": {
        "bg": "#F5F5F2", "surface": "#FFFFFF", "surface2": "#ECEDE9", "text": "#17181A",
        "muted": "#5E6268", "border": "#DCDCD6", "border_strong": "#BFBFB7",
        "primary": "#D9C900", "on_primary": "#17181A", "secondary": "#008F9A", "on_secondary": "#191919",
        "success": "#15803D", "warning": "#B45309", "error": "#BA1A1A",
        "entry_bg": "#FFFFFF", "entry_fg": "#17181A", "sel_bg": "#F4EEA8", "sel_fg": "#17181A",
        "log_bg": "#FFFFFF", "log_fg": "#17181A",
    },
}
NAV = [("Dashboard","dashboard"),("Fetch","fetch"),("Process","process"),("Hook","hook"),("Upload (Optional)","upload"),("Logs & Status","logs"),("Settings / Paths","settings")]


def _counts():
    raw = len(list(RAW_DIR.glob("*.mp4"))) if RAW_DIR.exists() else 0
    ready = len(list(READY_DIR.glob("*.mp4"))) if READY_DIR.exists() else 0
    final = len(list(FINAL_DIR.glob("*.mp4"))) if FINAL_DIR.exists() else 0
    uploaded = 0
    state_err = None
    try:
        state = load_state()
        clips = state.get("clips", {}) if isinstance(state, dict) else {}
        for c in clips.values():
            if isinstance(c, dict) and c.get("uploaded_at"):
                uploaded += 1
    except Exception as e:
        state_err = str(e)
    pending = 0
    if RAW_DIR.exists():
        ready_names = {p.name for p in READY_DIR.glob("*.mp4")} if READY_DIR.exists() else set()
        pending = len([p for p in RAW_DIR.glob("*.mp4") if p.name not in ready_names])
    return {"raw": raw, "ready": ready, "final": final, "uploaded": uploaded, "pending": pending, "state_error": state_err}

def _fmt_mtime(p: Path):
    try: return time.strftime("%Y-%m-%d %H:%M", time.localtime(p.stat().st_mtime))
    except Exception: return "-"

def _file_size(p: Path):
    try:
        b = p.stat().st_size
        for u in ("B","KB","MB","GB"):
            if b < 1024 or u == "GB": return f"{b:.0f} {u}" if u=="B" else f"{b:.1f} {u}"
            b /= 1024
    except Exception: return "-"
    return "-"

def _read_last_lines(path: Path, n=250):
    if not path.exists(): return f"(log belum ada: {path})"
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[-n:]) if lines else "(log kosong)"
    except Exception as e: return f"(gagal baca log: {e})"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Roman - Clip Pipeline")
        self.geometry("1360x840")
        self.minsize(1180, 720)
        self._set_icon()
        self.theme_name = self._load_theme_pref()
        self.log_q = queue.Queue()
        self.proc = None
        self.busy = False
        self.current_page = "dashboard"
        self.nav_buttons = {}
        self.page_frames = {}
        self.cards = []
        self.muted = []
        self.ghosts = []
        self.primaries = []
        self.entries = []
        self.texts = []
        self._build_ui()
        self.apply_theme()
        self.show_page("dashboard")
        self.refresh_all()
        self._poll_log_queue()
        self._schedule_log_tail()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _set_icon(self):
        icon_ico = BASE_DIR / "assets" / "roman.ico"
        icon_png = BASE_DIR / "assets" / "roman.png"
        if icon_png.exists():
            try:
                self._icon_photo = tk.PhotoImage(file=str(icon_png))
                self.iconphoto(True, self._icon_photo)
            except Exception: pass
        if os.name == "nt" and icon_ico.exists():
            try: self.iconbitmap(default=str(icon_ico))
            except Exception: pass
            self.after(10, self._force_windows_icon, icon_ico)

    def _force_windows_icon(self, icon_ico: Path):
        if os.name != "nt" or not icon_ico.exists(): return
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            self.update_idletasks()
            hwnd = wintypes.HWND(self.winfo_id())
            try:
                user32.GetAncestor.restype = wintypes.HWND
                user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
                root = user32.GetAncestor(hwnd, 2)
                if root: hwnd = wintypes.HWND(root)
            except Exception: pass
            GCL_HICON, GCL_HICONSM = -14, -34
            WM_SETICON, ICON_SMALL, ICON_BIG, IMAGE_ICON, LR_LOADFROMFILE = 0x0080, 0, 1, 1, 0x00000010
            user32.LoadImageW.restype = wintypes.HANDLE
            user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
            user32.SendMessageW.restype = wintypes.LPARAM
            user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
            cx, cy = user32.GetSystemMetrics(11), user32.GetSystemMetrics(12)
            cxsm, cysm = user32.GetSystemMetrics(49), user32.GetSystemMetrics(50)
            ico = str(icon_ico)
            hicon_big = user32.LoadImageW(None, ico, IMAGE_ICON, cx, cy, LR_LOADFROMFILE)
            hicon_small = user32.LoadImageW(None, ico, IMAGE_ICON, cxsm, cysm, LR_LOADFROMFILE)
            def _set_class(idx, h):
                try:
                    fn = user32.SetClassLongPtrW; fn.restype = wintypes.ULONG_PTR; fn.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.ULONG_PTR]; return fn(hwnd, idx, h)
                except AttributeError:
                    fn = user32.SetClassLongW; fn.restype = wintypes.DWORD; fn.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.DWORD]; return fn(hwnd, idx, h)
            if hicon_big: user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon_big); _set_class(GCL_HICON, hicon_big)
            if hicon_small: user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon_small); _set_class(GCL_HICONSM, hicon_small)
        except Exception: pass

    def t(self): return THEMES[self.theme_name]

    def _build_ui(self):
        self.style = ttk.Style(self)
        try: self.style.theme_use("clam")
        except Exception: pass
        self.root_frame = tk.Frame(self); self.root_frame.pack(fill="both", expand=True)
        self.sidebar = tk.Frame(self.root_frame, width=260); self.sidebar.pack(side="left", fill="y"); self.sidebar.pack_propagate(False)
        self.content = tk.Frame(self.root_frame); self.content.pack(side="left", fill="both", expand=True)
        brand = tk.Frame(self.sidebar); brand.pack(fill="x", padx=20, pady=(20, 10))
        self.brand_title = tk.Label(brand, text="ROMAN", font=("Segoe UI", 18, "bold"), anchor="w"); self.brand_title.pack(fill="x")
        self.brand_sub = tk.Label(brand, text="CLIP PIPELINE UTILITY", font=("Segoe UI", 8, "bold"), anchor="w"); self.brand_sub.pack(fill="x", pady=(2,0)); self.muted.append(self.brand_sub)
        self.nav_wrap = tk.Frame(self.sidebar); self.nav_wrap.pack(fill="x", padx=10, pady=(10,10))
        for label, key in NAV:
            b = tk.Button(self.nav_wrap, text=f"  {label}", anchor="w", font=("Segoe UI", 10), relief="flat", bd=0, padx=12, pady=10, cursor="hand2", command=lambda k=key: self.show_page(k))
            b.pack(fill="x", pady=2); self.nav_buttons[key]=b
        tk.Frame(self.sidebar).pack(fill="both", expand=True)
        self.mode_card = tk.Frame(self.sidebar, highlightthickness=1, bd=0); self.mode_card.pack(fill="x", padx=16, pady=(0,8)); self.cards.append(self.mode_card)
        self.mode_lbl = tk.Label(self.mode_card, text="MODE", font=("Segoe UI", 8, "bold")); self.mode_lbl.pack(anchor="w", padx=12, pady=(10,6)); self.muted.append(self.mode_lbl)
        mr = tk.Frame(self.mode_card); mr.pack(fill="x", padx=12, pady=(0,10)); self.mode_row = mr
        self.dark_btn = tk.Button(mr, text="Dark", relief="flat", bd=0, padx=10, pady=6, cursor="hand2", command=lambda:self.set_theme("dark")); self.dark_btn.pack(side="left", fill="x", expand=True, padx=(0,4))
        self.light_btn = tk.Button(mr, text="Light", relief="flat", bd=0, padx=10, pady=6, cursor="hand2", command=lambda:self.set_theme("light")); self.light_btn.pack(side="left", fill="x", expand=True, padx=(4,0))
        self.ver_card = tk.Frame(self.sidebar, highlightthickness=1, bd=0); self.ver_card.pack(fill="x", padx=16, pady=(0,16)); self.cards.append(self.ver_card)
        self.ver_title = tk.Label(self.ver_card, text="Version 2.4.0 (Stable)", font=("Segoe UI", 9, "bold")); self.ver_title.pack(anchor="w", padx=12, pady=(10,2))
        self.ver_sub = tk.Label(self.ver_card, text="Environment: Local Pipeline", font=("Segoe UI", 8)); self.ver_sub.pack(anchor="w", padx=12, pady=(0,10)); self.muted.append(self.ver_sub)
        self.topbar = tk.Frame(self.content, highlightthickness=1, bd=0); self.topbar.pack(fill="x")
        self.breadcrumb = tk.Label(self.topbar, text="Roman / Dashboard", font=("Segoe UI", 9), anchor="w"); self.breadcrumb.pack(side="left", padx=24, pady=14); self.muted.append(self.breadcrumb)
        self.top_status = tk.Label(self.topbar, text="SYSTEM READY", font=("Segoe UI", 9, "bold"), anchor="e"); self.top_status.pack(side="right", padx=24, pady=14)
        self.page_container = tk.Frame(self.content); self.page_container.pack(fill="both", expand=True)
        self._build_pages()

    def _card(self, parent, title=None, subtitle=None):
        frame = tk.Frame(parent, highlightthickness=1, bd=0)
        self.cards.append(frame)
        if title:
            hdr = tk.Frame(frame); hdr.pack(fill="x", padx=16, pady=(14,8))
            t = tk.Label(hdr, text=title, font=("Segoe UI", 12, "bold"), anchor="w"); t.pack(fill="x")
            frame._title = t; frame._hdr = hdr
            if subtitle:
                s = tk.Label(hdr, text=subtitle, font=("Segoe UI", 9), anchor="w", justify="left", wraplength=980); s.pack(fill="x", pady=(4,0))
                frame._subtitle = s; self.muted.append(s)
        return frame

    def _primary(self, parent, text, cmd):
        b = tk.Button(parent, text=text, command=cmd, font=("Segoe UI", 10, "bold"), relief="flat", bd=0, padx=14, pady=10, cursor="hand2")
        self.primaries.append(b); return b
    def _ghost(self, parent, text, cmd):
        b = tk.Button(parent, text=text, command=cmd, font=("Segoe UI", 9), relief="flat", bd=0, padx=12, pady=8, cursor="hand2", highlightthickness=1)
        self.ghosts.append(b); return b
    def _label(self, parent, text, size=9, bold=False, muted=False, wrap=900):
        f = ("Segoe UI", size, "bold") if bold else ("Segoe UI", size)
        l = tk.Label(parent, text=text, font=f, anchor="w", justify="left", wraplength=wrap)
        if muted: self.muted.append(l)
        return l


    def _build_pages(self):
        for _, key in NAV:
            f = tk.Frame(self.page_container)
            self.page_frames[key] = f
        self._build_dashboard()
        self._build_fetch()
        self._build_process()
        self._build_hook()
        self._build_upload()
        self._build_logs()
        self._build_settings()

    def show_page(self, key):
        for k, f in self.page_frames.items():
            f.pack_forget()
        self.page_frames[key].pack(fill="both", expand=True)
        self.current_page = key
        label = next((l for l, k in NAV if k == key), key)
        self.breadcrumb.config(text=f"Roman / {label}")
        self._style_nav()
        if key == "logs": self.refresh_logs()
        if key in ("dashboard", "process", "hook", "upload"): self.refresh_all()

    def _build_dashboard(self):
        p = self.page_frames["dashboard"]
        wrap = tk.Frame(p); wrap.pack(fill="both", expand=True, padx=24, pady=20)
        hdr = tk.Frame(wrap); hdr.pack(fill="x", pady=(0,14))
        self._label(hdr, "Pipeline Dashboard", 24, True, wrap=900).pack(anchor="w")
        self._label(hdr, "Local clip automation: fetch \u2192 process \u2192 hook \u2192 (upload optional)", 10, muted=True, wrap=1000).pack(anchor="w", pady=(4,0))
        cards = tk.Frame(wrap); cards.pack(fill="x", pady=(0,14))
        for i in range(4): cards.grid_columnconfigure(i, weight=1)
        self.stat_vars = {}
        defs = [("Raw Clips", "raw", "Fetched videos in raw folder", "raw"),
                ("Ready Clips", "ready", "Processed & waiting for hook", "ready"),
                ("Final Clips", "final", "Hooked & ready for review", "final"),
                ("Uploaded", "uploaded", "Synced to YouTube", "uploaded")]
        for i,(title,key,sub,color_key) in enumerate(defs):
            c = self._card(cards); c.grid(row=0, column=i, sticky="nsew", padx=(0 if i==0 else 6, 0 if i==3 else 6))
            inner = tk.Frame(c); inner.pack(fill="x", padx=16, pady=16); c._inner = inner
            lbl = tk.Label(inner, text=title.upper(), font=("Segoe UI", 8, "bold"), anchor="w"); lbl.pack(fill="x"); self.muted.append(lbl)
            v = tk.StringVar(value="0"); self.stat_vars[key]=v
            val = tk.Label(inner, textvariable=v, font=("Segoe UI", 30, "bold"), anchor="w"); val.pack(fill="x", pady=(8,4)); c._val = val; c._val_kind = color_key
            subl = tk.Label(inner, text=sub, font=("Segoe UI", 8), anchor="w"); subl.pack(fill="x"); self.muted.append(subl); c._inner = inner

        bottom = tk.Frame(wrap); bottom.pack(fill="both", expand=True)
        bottom.grid_columnconfigure(0, weight=3); bottom.grid_columnconfigure(1, weight=2)
        # recent activity
        act = self._card(bottom, "Recent Activity"); act.grid(row=0, column=0, sticky="nsew", padx=(0,8))
        self.dash_activity = tk.Text(act, height=12, font=("Consolas", 9), relief="flat", bd=0, wrap="none")
        self.dash_activity.pack(fill="both", expand=True, padx=12, pady=(0,10))
        self._make_text_readonly(self.dash_activity); self.texts.append(self.dash_activity)
        # quick actions
        qa = self._card(bottom, "Quick Actions"); qa.grid(row=0, column=1, sticky="nsew", padx=(8,0))
        qinner = tk.Frame(qa); qinner.pack(fill="both", expand=True, padx=16, pady=(0,10)); qa._inner=qinner
        self.quick_fetch_btn = self._primary(qinner, "Fetch New Clips", self.run_fetch)
        self.quick_fetch_btn.pack(fill="x", pady=(0,8))
        self.quick_process_btn = self._ghost(qinner, "Process Pending Raw", self.run_process_pending)
        self.quick_process_btn.pack(fill="x", pady=(0,8))
        self.quick_open_ready = self._ghost(qinner, "Open Ready Folder", lambda: self.open_path(READY_DIR))
        self.quick_open_ready.pack(fill="x", pady=(0,14))
        self.sys_status_lbl = tk.Label(qinner, text="SYSTEM STATUS: IDLE", font=("Segoe UI", 8), anchor="w", justify="left", wraplength=360)
        self.sys_status_lbl.pack(fill="x", side="bottom"); self.muted.append(self.sys_status_lbl); self._sys_status_lbl = self.sys_status_lbl

    def _build_fetch(self):
        p = self.page_frames["fetch"]; wrap = tk.Frame(p); wrap.pack(fill="both", expand=True, padx=24, pady=20)
        top = tk.Frame(wrap); top.pack(fill="x", pady=(0,10))
        self._label(top, "Fetch", 22, True).pack(side="left")
        self._ghost(top, "Open raw folder", lambda: self.open_path(RAW_DIR)).pack(side="right")
        main = tk.Frame(wrap); main.pack(fill="both", expand=True)
        main.grid_columnconfigure(0, weight=3); main.grid_columnconfigure(1, weight=2); main.grid_rowconfigure(0, weight=1)
        left = self._card(main, "Manual Fetch", "Paste one or more links (VOD/clip). One per line.")
        left.grid(row=0, column=0, sticky="nsew", padx=(0,8))
        linner = tk.Frame(left); linner.pack(fill="both", expand=True, padx=16, pady=(0,16)); left._inner = linner
        self._label(linner, "VIDEO URL / LINKS (ONE PER LINE)", 8, True, muted=True).pack(anchor="w", pady=(0,6))
        self.fetch_text = tk.Text(linner, height=8, font=("Consolas", 10), relief="flat", bd=1, wrap="none")
        self.fetch_text.pack(fill="x", pady=(0,10)); self.texts.append(self.fetch_text)
        hint = self._label(linner, "Mendukung Twitch/YouTube VOD. Untuk VOD, pipeline bisa cari momen highlight otomatis.", 8, muted=True, wrap=700)
        hint.pack(anchor="w", pady=(0,10))
        br = tk.Frame(linner); br.pack(fill="x"); linner._br = br
        self.fetch_links_btn = self._primary(br, "Fetch Links", self.run_fetch_links); self.fetch_links_btn.pack(side="left")
        self._ghost(br, "Simpan ke manual_urls.txt", self.save_manual_urls).pack(side="left", padx=(8,0))
        self._ghost(br, "Muat manual_urls.txt", self.load_manual_urls).pack(side="left", padx=(8,0))

        right = tk.Frame(main); right.grid(row=0, column=1, sticky="nsew", padx=(8,0))
        right.grid_rowconfigure(1, weight=1); right.grid_columnconfigure(0, weight=1)
        act = self._card(right, "Actions"); act.grid(row=0, column=0, sticky="ew", pady=(0,8))
        ainner = tk.Frame(act); ainner.pack(fill="x", padx=16, pady=(0,16)); act._inner=ainner
        self._ghost(ainner, "Scan channel (fetch otomatis)", self.run_fetch).pack(fill="x", pady=(0,8))
        self._ghost(ainner, "Cari momen dari link (VOD)", self.run_find_moments_only).pack(fill="x", pady=(0,8))
        self._ghost(ainner, "Open raw folder", lambda: self.open_path(RAW_DIR)).pack(fill="x")
        note = self._card(right, "Quick Note", "Twitch clip scraping bisa 403. Gunakan manual_urls.txt / paste link. VOD besar dipotong per momen (tanpa download full).")
        note.grid(row=1, column=0, sticky="nsew")

        # bottom log
        logc = self._card(wrap, "Fetch Log"); logc.pack(fill="both", expand=True, pady=(12,0))
        self.fetch_log = tk.Text(logc, height=10, font=("Consolas", 9), relief="flat", bd=0, wrap="none")
        self.fetch_log.pack(fill="both", expand=True, padx=12, pady=(0,10)); self._make_text_readonly(self.fetch_log); self.texts.append(self.fetch_log)


    def _build_process(self):
        p = self.page_frames["process"]; wrap = tk.Frame(p); wrap.pack(fill="both", expand=True, padx=24, pady=20)
        top = tk.Frame(wrap); top.pack(fill="x", pady=(0,10))
        self._label(top, "Process", 22, True).pack(side="left")
        btns = tk.Frame(top); btns.pack(side="right")
        self._ghost(btns, "Open raw", lambda: self.open_path(RAW_DIR)).pack(side="left", padx=(0,8))
        self._ghost(btns, "Open ready", lambda: self.open_path(READY_DIR)).pack(side="left")
        cards = tk.Frame(wrap); cards.pack(fill="x", pady=(0,12))
        cards.grid_columnconfigure(0, weight=1); cards.grid_columnconfigure(1, weight=1)
        c1 = self._card(cards, "Processing Status", "Raw/ready queue overview."); c1.grid(row=0,column=0,sticky="nsew", padx=(0,8))
        i1 = tk.Frame(c1); i1.pack(fill="x", padx=16, pady=(0,16)); c1._inner=i1
        self.proc_pending_var = tk.StringVar(value="Pending: 0")
        self.proc_ready_var = tk.StringVar(value="Ready: 0")
        tk.Label(i1, textvariable=self.proc_pending_var, font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x")
        tk.Label(i1, textvariable=self.proc_ready_var, font=("Segoe UI", 11), anchor="w").pack(fill="x", pady=(4,0))
        self.proc_status_lbl = self._label(i1, "Ready = file ada di videos/ready/ dan ukuran > 0.", 8, muted=True); self.proc_status_lbl.pack(fill="x", pady=(8,0))
        c2 = self._card(cards, "Actions", "Proses clip raw menjadi video vertical siap hook."); c2.grid(row=0,column=1,sticky="nsew", padx=(8,0))
        i2 = tk.Frame(c2); i2.pack(fill="x", padx=16, pady=(0,16)); c2._inner=i2
        self._primary(i2, "Process All Pending", self.run_process_pending).pack(fill="x", pady=(0,8))
        row = tk.Frame(i2); row.pack(fill="x"); i2._row=row
        self.raw_target_var = tk.StringVar(value="Semua raw pending")
        self.raw_target_combo = ttk.Combobox(row, textvariable=self.raw_target_var, state="readonly", width=40)
        self.raw_target_combo.pack(side="left", fill="x", expand=True)
        self._ghost(row, "Process Selected", self.run_process_selected).pack(side="left", padx=(8,0))
        self._ghost(i2, "Refresh", self.refresh_all).pack(anchor="w", pady=(8,0))

        table = self._card(wrap, "Raw Clips (queue)"); table.pack(fill="both", expand=True)
        self.raw_list = tk.Text(table, height=14, font=("Consolas", 9), relief="flat", bd=0, wrap="none")
        self.raw_list.pack(fill="both", expand=True, padx=12, pady=(0,12)); self._make_text_readonly(self.raw_list); self.texts.append(self.raw_list)

    def _build_hook(self):
        p = self.page_frames["hook"]; wrap = tk.Frame(p); wrap.pack(fill="both", expand=True, padx=24, pady=20)
        top = tk.Frame(wrap); top.pack(fill="x", pady=(0,10))
        self._label(top, "Hook", 22, True).pack(side="left")
        self._ghost(top, "Open final folder", lambda: self.open_path(FINAL_DIR)).pack(side="right")
        main = tk.Frame(wrap); main.pack(fill="both", expand=True)
        main.grid_columnconfigure(0, weight=3); main.grid_columnconfigure(1, weight=2)
        left = self._card(main, "Hook Editor", "Pilih video ready, tulis hook text, lalu render ke videos/final/.")
        left.grid(row=0, column=0, sticky="nsew", padx=(0,8))
        li = tk.Frame(left); li.pack(fill="both", expand=True, padx=16, pady=(0,16)); left._inner=li
        self._label(li, "TARGET READY VIDEO", 8, True, muted=True).pack(anchor="w", pady=(0,6))
        row = tk.Frame(li); row.pack(fill="x", pady=(0,10)); li._row=row
        self.hook_target_var = tk.StringVar(value="(belum ada video ready)")
        self.hook_target_combo = ttk.Combobox(row, textvariable=self.hook_target_var, state="readonly")
        self.hook_target_combo.pack(side="left", fill="x", expand=True)
        self._ghost(row, "Refresh", self.refresh_hook_targets).pack(side="left", padx=(8,0))
        self._label(li, "HOOK TEXT", 8, True, muted=True).pack(anchor="w", pady=(4,6))
        self.hook_text = tk.Text(li, height=5, font=("Segoe UI", 11), relief="flat", bd=1, wrap="word")
        self.hook_text.pack(fill="x", pady=(0,8)); self.texts.append(self.hook_text)
        self._label(li, "Tip: hook singkat, kontras, aman di area atas (margin aman).", 8, muted=True).pack(anchor="w", pady=(0,10))
        ar = tk.Frame(li); ar.pack(fill="x"); li._ar=ar
        self._primary(ar, "Apply Hook / Render", self.run_hook).pack(side="left")
        self._ghost(ar, "Buka folder final", lambda: self.open_path(FINAL_DIR)).pack(side="left", padx=(8,0))

        right = self._card(main, "Ready Videos"); right.grid(row=0, column=1, sticky="nsew", padx=(8,0))
        self.ready_list = tk.Text(right, height=18, font=("Consolas", 9), relief="flat", bd=0, wrap="none")
        self.ready_list.pack(fill="both", expand=True, padx=12, pady=(0,12)); self._make_text_readonly(self.ready_list); self.texts.append(self.ready_list)

    def _build_upload(self):
        p = self.page_frames["upload"]; wrap = tk.Frame(p); wrap.pack(fill="both", expand=True, padx=24, pady=20)
        self._label(wrap, "Upload (Optional)", 22, True).pack(anchor="w")
        self._label(wrap, "Upload aman: default OFF mindset. Cooldown 3 jam diterapkan oleh upload.py (bisa override manual).", 9, muted=True, wrap=1000).pack(anchor="w", pady=(4,14))
        main = tk.Frame(wrap); main.pack(fill="both", expand=True)
        main.grid_columnconfigure(0, weight=3); main.grid_columnconfigure(1, weight=2)
        left = self._card(main, "Upload Control", "Pilih video final/ready dan upload ke YouTube.")
        left.grid(row=0, column=0, sticky="nsew", padx=(0,8))
        li = tk.Frame(left); li.pack(fill="both", expand=True, padx=16, pady=(0,16)); left._inner=li
        self._label(li, "TARGET VIDEO (final preferred)", 8, True, muted=True).pack(anchor="w", pady=(0,6))
        row = tk.Frame(li); row.pack(fill="x", pady=(0,10)); li._row=row
        self.upload_target_var = tk.StringVar(value="(auto: next pending ready)")
        self.upload_target_combo = ttk.Combobox(row, textvariable=self.upload_target_var, state="readonly")
        self.upload_target_combo.pack(side="left", fill="x", expand=True)
        self._ghost(row, "Refresh", self.refresh_upload_targets).pack(side="left", padx=(8,0))
        self.no_cooldown_var = tk.BooleanVar(value=False)
        self.no_cooldown_cb = tk.Checkbutton(li, text="Override cooldown (--no-cooldown)", variable=self.no_cooldown_var, anchor="w")
        self.no_cooldown_cb.pack(fill="x", pady=(0,10))
        ar = tk.Frame(li); ar.pack(fill="x"); li._ar=ar
        self._primary(ar, "Upload Selected/Next", self.run_upload).pack(side="left")
        self._ghost(ar, "Open final folder", lambda: self.open_path(FINAL_DIR)).pack(side="left", padx=(8,0))
        self.upload_note = self._label(li, "Butuh config YouTube OAuth di config/config.json + client_secrets/token (jangan commit rahasia).", 8, muted=True, wrap=700)
        self.upload_note.pack(anchor="w", pady=(12,0))

        right = self._card(main, "Upload Notes / Status"); right.grid(row=0, column=1, sticky="nsew", padx=(8,0))
        ri = tk.Frame(right); ri.pack(fill="both", expand=True, padx=16, pady=(0,16)); right._inner=ri
        self.upload_status = tk.Text(ri, height=16, font=("Consolas", 9), relief="flat", bd=0, wrap="word")
        self.upload_status.pack(fill="both", expand=True); self._make_text_readonly(self.upload_status); self.texts.append(self.upload_status)


    def _build_logs(self):
        p = self.page_frames["logs"]; wrap = tk.Frame(p); wrap.pack(fill="both", expand=True, padx=24, pady=20)
        top = tk.Frame(wrap); top.pack(fill="x", pady=(0,10))
        self._label(top, "Logs & Status", 22, True).pack(side="left")
        self._ghost(top, "Refresh", self.refresh_logs).pack(side="right")
        main = tk.Frame(wrap); main.pack(fill="both", expand=True)
        main.grid_columnconfigure(0, weight=3); main.grid_columnconfigure(1, weight=2)
        left = self._card(main, "Live Log (tail)"); left.grid(row=0, column=0, sticky="nsew", padx=(0,8))
        self.log_text = tk.Text(left, height=24, font=("Consolas", 9), relief="flat", bd=0, wrap="none")
        self.log_text.pack(fill="both", expand=True, padx=12, pady=(0,10)); self._make_text_readonly(self.log_text); self.texts.append(self.log_text)
        right = tk.Frame(main); right.grid(row=0, column=1, sticky="nsew", padx=(8,0))
        st = self._card(right, "Status"); st.pack(fill="x", pady=(0,8))
        si = tk.Frame(st); si.pack(fill="x", padx=16, pady=(0,16)); st._inner=si
        self.status_line = tk.Label(si, text="SYSTEM READY", font=("Segoe UI", 11, "bold"), anchor="w"); self.status_line.pack(fill="x")
        self.status_detail = tk.Label(si, text="-", font=("Segoe UI", 9), anchor="w", justify="left", wraplength=420)
        self.status_detail.pack(fill="x", pady=(6,0)); self.muted.append(self.status_detail)
        paths = self._card(right, "Quick Paths"); paths.pack(fill="both", expand=True)
        pi = tk.Frame(paths); pi.pack(fill="x", padx=16, pady=(0,16)); paths._inner=pi
        for label, path in [("Open raw", RAW_DIR), ("Open ready", READY_DIR), ("Open final", FINAL_DIR), ("Open logs", BASE_DIR / "logs"), ("Open state.json", STATE_FILE)]:
            cmd = (lambda p=path: self.open_path(p))
            self._ghost(pi, label, cmd).pack(fill="x", pady=3)

    def _build_settings(self):
        p = self.page_frames["settings"]; wrap = tk.Frame(p); wrap.pack(fill="both", expand=True, padx=24, pady=20)
        self._label(wrap, "Settings / Paths", 22, True).pack(anchor="w")
        self._label(wrap, "Konfigurasi lokal & path penting. (Tanpa ubah logika pipeline.)", 9, muted=True).pack(anchor="w", pady=(4,14))
        main = tk.Frame(wrap); main.pack(fill="both", expand=True)
        main.grid_columnconfigure(0, weight=1); main.grid_columnconfigure(1, weight=1)
        left = self._card(main, "Paths"); left.grid(row=0,column=0,sticky="nsew", padx=(0,8))
        li = tk.Frame(left); li.pack(fill="both", expand=True, padx=16, pady=(0,16)); left._inner=li
        for k,v in [("BASE_DIR", str(BASE_DIR)), ("videos/raw", str(RAW_DIR)), ("videos/ready", str(READY_DIR)), ("videos/final", str(FINAL_DIR)),
                    ("logs/pipeline.log", str(PIPELINE_LOG)), ("data/state.json", str(STATE_FILE)), ("Whisper cache", str(WHISPER_CACHE))]:
            row = tk.Frame(li); row.pack(fill="x", pady=4); li_row=row
            tk.Label(row, text=k, font=("Segoe UI", 8, "bold"), width=18, anchor="w").pack(side="left")
            e = tk.Entry(row, font=("Consolas", 9), relief="flat", bd=1)
            e.insert(0, v); e.configure(state="readonly")
            e.pack(side="left", fill="x", expand=True, ipady=4); self.entries.append(e)
        right = self._card(main, "Environment / Actions"); right.grid(row=0,column=1,sticky="nsew", padx=(8,0))
        ri = tk.Frame(right); ri.pack(fill="both", expand=True, padx=16, pady=(0,16)); right._inner=ri
        self.env_label = tk.Label(ri, text=self._env_text(), font=("Consolas", 9), justify="left", anchor="nw")
        self.env_label.pack(fill="x", pady=(0,12)); self.muted.append(self.env_label)
        self._ghost(ri, "Open config folder", lambda: self.open_path(CONFIG_FILE.parent)).pack(fill="x", pady=3)
        self._ghost(ri, "Open pipeline.log", lambda: self.open_path(PIPELINE_LOG)).pack(fill="x", pady=3)
        self._ghost(ri, "Open app log", lambda: self.open_path(APP_LOG_FILE)).pack(fill="x", pady=3)
        self._ghost(ri, "Refresh status", self.refresh_all).pack(fill="x", pady=3)


    # ---------- helpers ----------
    def _make_text_readonly(self, widget):
        widget.bind("<Key>", lambda e: "break" if not (e.state & 4 and e.keysym.lower() in ("c","a")) else None)

    def _set_text(self, widget, text):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)
        widget.configure(state="normal")
        # keep selectable but not editable
        widget.bind("<Key>", lambda e: "break" if not (e.state & 4 and e.keysym.lower() in ("c","a")) else None)

    def _env_text(self):
        py = str(PY) if PY.exists() else f"{PY} (missing)"
        return f"Python: {py}\nBASE_DIR: {BASE_DIR}\nWhisper cache: {WHISPER_CACHE}\nTheme: {self.theme_name}"

    # ---------- theme ----------
    def _load_theme_pref(self):
        try:
            if CONFIG_FILE.exists():
                data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
                t = str(data.get("ui_theme", "dark")).lower()
                return t if t in THEMES else "dark"
        except Exception:
            pass
        return "dark"

    def _save_theme_pref(self):
        data = {}
        try:
            if CONFIG_FILE.exists():
                data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            data = {}
        if not isinstance(data, dict):
            data = {}
        data["ui_theme"] = self.theme_name
        try:
            CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
            CONFIG_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except Exception:
            pass

    def set_theme(self, name):
        self.theme_name = name if name in THEMES else "dark"
        self._save_theme_pref()
        self.apply_theme()
        self.refresh_all()

    def apply_theme(self):
        p = self.t()
        self.configure(bg=p["bg"])
        self.root_frame.configure(bg=p["bg"])
        self.sidebar.configure(bg=p["bg"])
        self.content.configure(bg=p["bg"])
        self.page_container.configure(bg=p["bg"])
        for f in self.page_frames.values():
            f.configure(bg=p["bg"])
        # brand/top
        for w in (self.brand_title,): w.configure(bg=p["bg"], fg=p["text"])
        self.brand_sub.configure(bg=p["bg"], fg=p["muted"])
        self.nav_wrap.configure(bg=p["bg"])
        self.topbar.configure(bg=p["bg"], highlightbackground=p["border"], highlightcolor=p["border"])
        self.breadcrumb.configure(bg=p["bg"], fg=p["muted"])
        self.top_status.configure(bg=p["bg"], fg=p["success"])
        # mode/ver
        for card in (self.mode_card, self.ver_card):
            card.configure(bg=p["bg"], highlightbackground=p["border"], highlightcolor=p["border"])
        self.mode_lbl.configure(bg=p["bg"], fg=p["muted"])
        self.mode_row.configure(bg=p["bg"])
        for name, btn in (("dark", self.dark_btn), ("light", self.light_btn)):
            active = self.theme_name == name
            btn.configure(bg=p["surface2"] if active else p["bg"], fg=p["text"],
                          activebackground=p["surface2"], activeforeground=p["text"])
        self.ver_title.configure(bg=p["bg"], fg=p["text"])
        self.ver_sub.configure(bg=p["bg"], fg=p["muted"])
        # cards/labels/buttons
        for c in self.cards:
            c.configure(bg=p["surface"], highlightbackground=p["border"], highlightcolor=p["border"])
            for k in ("_hdr","_inner","_br","_row","_ar"):
                if hasattr(c, k):
                    getattr(c,k).configure(bg=p["surface"])
            if hasattr(c, "_title"): c._title.configure(bg=p["surface"], fg=p["text"])
            if hasattr(c, "_subtitle") and c._subtitle: c._subtitle.configure(bg=p["surface"], fg=p["muted"])
            if hasattr(c, "_val"):
                color = {"raw":p["text"],"ready":p["secondary"],"final":p["primary"],"uploaded":p["muted"]}.get(getattr(c,"_val_kind"), p["text"])
                c._val.configure(bg=p["surface"], fg=color)
        # all frames inside pages default
        for lab in self.muted:
            try: lab.configure(bg=lab.master.cget("bg"), fg=p["muted"])
            except Exception: pass
        # make titles on cards/special keep correct
        self.status_line.configure(bg=p["surface"], fg=p["success"])
        self.status_detail.configure(bg=p["surface"], fg=p["muted"])
        self.env_label.configure(bg=p["surface"], fg=p["muted"])
        self.sys_status_lbl.configure(fg=p["muted"])
        # primary/ghost
        for b in self.primaries:
            b.configure(bg=p["primary"], fg=p["on_primary"], activebackground=p["primary"], activeforeground=p["on_primary"])
        for b in self.ghosts:
            b.configure(bg=p["surface"], fg=p["text"], activebackground=p["surface2"], activeforeground=p["text"],
                        highlightbackground=p["border_strong"], highlightcolor=p["border_strong"])
        # entries/text
        for e in self.entries:
            e.configure(bg=p["surface2"], fg=p["text"], readonlybackground=p["surface2"], insertbackground=p["text"])
        for t in self.texts:
            try:
                t.configure(bg=p["log_bg"] if t in (getattr(self,"log_text",None), getattr(self,"fetch_log",None), getattr(self,"dash_activity",None)) else p["surface"],
                            fg=p["text"], insertbackground=p["text"], selectbackground=p["sel_bg"], selectforeground=p["sel_fg"],
                            highlightbackground=p["border"], highlightcolor=p["border_strong"])
            except Exception: pass
        # checkbox
        try:
            self.no_cooldown_cb.configure(bg=p["surface"], fg=p["text"], selectcolor=p["surface2"], activebackground=p["surface"], activeforeground=p["text"])
        except Exception: pass
        # ttk combobox style
        self.style.configure("R.TCombobox", fieldbackground=p["entry_bg"], background=p["surface2"], foreground=p["text"])
        for cb in ("raw_target_combo","hook_target_combo","upload_target_combo"):
            if hasattr(self, cb):
                try: getattr(self, cb).configure(style="R.TCombobox")
                except Exception: pass
        # nav + status color
        self._style_nav()
        self._sync_status_color()
        self._recolor_tree(self, p)

    def _recolor_tree(self, root, p):
        card_ids = {str(c) for c in self.cards}
        # stack entries: (widget, inside_card)
        stack = [(root, False)]
        while stack:
            w, inside_card = stack.pop()
            try:
                cls = type(w).__name__
                if str(w) in card_ids:
                    bg = p["surface"]
                    inside_card = True
                elif inside_card:
                    bg = p["surface"]
                else:
                    bg = p["bg"]
                if cls == "Button":
                    if w in self.primaries:
                        w.configure(bg=p["primary"], fg=p["on_primary"], activebackground=p["primary"], activeforeground=p["on_primary"], highlightbackground=p["primary"])
                    elif w in self.ghosts:
                        w.configure(bg=p["surface"], fg=p["text"], activebackground=p["surface2"], activeforeground=p["text"], highlightbackground=p["border_strong"], highlightcolor=p["border_strong"])
                    else:
                        w.configure(bg=bg, fg=p["text"], activebackground=p["surface2"], activeforeground=p["text"], highlightbackground=p["border"])
                elif cls == "Label":
                    fg = p["muted"] if w in self.muted else p["text"]
                    w.configure(bg=bg, fg=fg)
                elif cls in ("Frame", "LabelFrame"):
                    w.configure(bg=bg, highlightbackground=p["border"], highlightcolor=p["border"])
                elif cls in ("Text", "Entry"):
                    w.configure(bg=p["log_bg"], fg=p["text"], insertbackground=p["text"], selectbackground=p["sel_bg"], selectforeground=p["sel_fg"], highlightbackground=p["border"], highlightcolor=p["border_strong"])
                elif cls == "Checkbutton":
                    w.configure(bg=bg, fg=p["text"], selectcolor=p["surface2"], activebackground=bg, activeforeground=p["text"])
            except Exception:
                pass
            stack.extend((c, inside_card) for c in w.winfo_children())

    def _style_nav(self):
        p = self.t()
        for key, b in self.nav_buttons.items():
            active = key == self.current_page
            b.configure(bg=p["surface"] if active else p["bg"],
                        fg=p["secondary"] if active else p["muted"],
                        activebackground=p["surface2"], activeforeground=p["text"],
                        font=("Segoe UI", 10, "bold") if active else ("Segoe UI", 10))

    def _sync_status_color(self):
        p = self.t()
        color = p["secondary"] if self.busy else p["success"]
        if getattr(self, "status_line", None):
            self.status_line.configure(fg=color, bg=p["surface"])
        if getattr(self, "top_status", None):
            self.top_status.configure(fg=color, bg=p["bg"], text=("RUNNING..." if self.busy else "SYSTEM READY"))


    # ---------- actions ----------
    def open_path(self, path: Path):
        target = Path(path)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.suffix:
                self._set_status("Path belum ada", f"Tidak ditemukan: {target}", error=True)
                return
            target.mkdir(parents=True, exist_ok=True)
        try:
            if os.name == "nt":
                os.startfile(str(target))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(target)])
            else:
                subprocess.Popen(["xdg-open", str(target)])
        except Exception as e:
            messagebox.showerror("Gagal membuka path", str(e))

    def refresh_all(self):
        c = _counts()
        self._counts = c
        if hasattr(self, "stat_vars"):
            for k,v in self.stat_vars.items(): v.set(str(c.get(k,0)))
        if hasattr(self, "proc_pending_var"):
            self.proc_pending_var.set(f"Pending (raw belum ready): {c['pending']}")
            self.proc_ready_var.set(f"Ready: {c['ready']}")
        self._refresh_raw_targets()
        self.refresh_hook_targets()
        self.refresh_upload_targets()
        self._refresh_raw_list()
        self._refresh_ready_list()
        self._refresh_dash_activity()
        self._refresh_upload_status(c)
        detail = f"Raw {c['raw']} | Ready {c['ready']} | Final {c['final']} | Uploaded {c['uploaded']}"
        if c.get("state_error"): detail += f" | state.json error: {c['state_error']}"
        self._set_status("SYSTEM READY" if not self.busy else "RUNNING...", detail)
        if hasattr(self, "env_label"):
            self.env_label.configure(text=self._env_text())
        self._sync_status_color()

    def _refresh_raw_targets(self):
        raw = sorted([p for p in RAW_DIR.glob("*.mp4") if p.is_file()], key=lambda x: x.stat().st_mtime, reverse=True) if RAW_DIR.exists() else []
        ready_names = {p.name for p in READY_DIR.glob("*.mp4")} if READY_DIR.exists() else set()
        vals = ["Semua raw pending"] + [p.name for p in raw]
        if hasattr(self, "raw_target_combo"):
            self.raw_target_combo["values"] = vals
            if self.raw_target_var.get() not in vals:
                # prefer first pending
                pending = [p.name for p in raw if p.name not in ready_names]
                self.raw_target_var.set(pending[0] if pending else vals[0])

    def refresh_hook_targets(self):
        ready = sorted([p for p in READY_DIR.glob("*.mp4") if p.is_file()], key=lambda x: x.stat().st_mtime, reverse=True) if READY_DIR.exists() else []
        vals = [p.name for p in ready] or ["(belum ada video ready)"]
        if hasattr(self, "hook_target_combo"):
            self.hook_target_combo["values"] = vals
            if self.hook_target_var.get() not in vals:
                self.hook_target_var.set(vals[0])

    def refresh_upload_targets(self):
        final = sorted([p for p in FINAL_DIR.glob("*.mp4") if p.is_file()], key=lambda x: x.stat().st_mtime, reverse=True) if FINAL_DIR.exists() else []
        ready = sorted([p for p in READY_DIR.glob("*.mp4") if p.is_file()], key=lambda x: x.stat().st_mtime, reverse=True) if READY_DIR.exists() else []
        vals = ["(auto: next pending ready)"] + [f"final/{p.name}" for p in final] + [f"ready/{p.name}" for p in ready]
        if hasattr(self, "upload_target_combo"):
            self.upload_target_combo["values"] = vals
            if self.upload_target_var.get() not in vals:
                self.upload_target_var.set(vals[0])

    def _refresh_raw_list(self):
        if not hasattr(self, "raw_list"): return
        rows = []
        raw = sorted([p for p in RAW_DIR.glob("*.mp4") if p.is_file()], key=lambda x: x.stat().st_mtime, reverse=True) if RAW_DIR.exists() else []
        ready_names = {p.name for p in READY_DIR.glob("*.mp4")} if READY_DIR.exists() else set()
        for p in raw:
            st = "READY" if p.name in ready_names else "PENDING"
            rows.append(f"{st:<8}  {_fmt_mtime(p):<16}  {_file_size(p):>8}  {p.name}")
        self._set_text(self.raw_list, "\n".join(rows) if rows else "(tidak ada file di videos/raw/)")

    def _refresh_ready_list(self):
        if not hasattr(self, "ready_list"): return
        rows = []
        ready = sorted([p for p in READY_DIR.glob("*.mp4") if p.is_file()], key=lambda x: x.stat().st_mtime, reverse=True) if READY_DIR.exists() else []
        final_names = {p.name for p in FINAL_DIR.glob("*.mp4")} if FINAL_DIR.exists() else set()
        for p in ready:
            st = "HOOKED" if p.name in final_names else "READY"
            rows.append(f"{st:<8}  {_fmt_mtime(p):<16}  {_file_size(p):>8}  {p.name}")
        self._set_text(self.ready_list, "\n".join(rows) if rows else "(tidak ada file di videos/ready/)")

    def _refresh_dash_activity(self):
        if not hasattr(self, "dash_activity"): return
        # show recent activity from log tail, filtered
        lines = _read_last_lines(PIPELINE_LOG, 120).splitlines()
        interesting = [ln for ln in lines if any(x in ln for x in ("[INFO]", "[ERROR]", "[WARN]", "Uploaded", "Render", "Fetch", "Hook"))]
        tail = interesting[-12:] if interesting else lines[-8:]
        self._set_text(self.dash_activity, "\n".join(tail) if tail else "(belum ada aktivitas)")

    def _refresh_upload_status(self, c):
        if not hasattr(self, "upload_status"): return
        lines = []
        lines.append(f"Raw: {c['raw']}   Ready: {c['ready']}   Final: {c['final']}   Uploaded: {c['uploaded']}")
        lines.append("")
        lines.append("Cooldown: 3 jam (dikelola upload.py lewat state.json:last_upload_at).")
        lines.append("Gunakan --no-cooldown hanya untuk upload manual.")
        lines.append("")
        lines.append("Target default: next pending ready (belum uploaded).")
        lines.append("Atau pilih file final/ready dari dropdown.")
        lines.append("")
        # last upload info
        try:
            state = load_state()
            last = state.get("last_upload_at")
            if last: lines.append(f"last_upload_at: {last}")
        except Exception:
            pass
        self._set_text(self.upload_status, "\n".join(lines))

    def _set_status(self, line, detail="", error=False):
        if hasattr(self, "status_line"):
            self.status_line.configure(text=line)
        if hasattr(self, "status_detail"):
            self.status_detail.configure(text=detail or "-")
        if hasattr(self, "sys_status_lbl"):
            self.sys_status_lbl.configure(text=f"SYSTEM STATUS: {'ERROR' if error else ('RUNNING' if self.busy else 'IDLE')}  |  {detail or line}")
        self._sync_status_color()

    def set_busy(self, busy, msg=""):
        self.busy = busy
        # enable/disable key buttons
        for b in self.primaries:
            try: b.configure(state=("disabled" if busy else "normal"))
            except Exception: pass
        for b in self.ghosts:
            try: b.configure(state=("disabled" if busy else "normal"))
            except Exception: pass
        if busy:
            self._set_status("RUNNING...", msg or "Pipeline sedang berjalan...")
        else:
            self.refresh_all()
        self._sync_status_color()


    # ---------- log tail ----------
    def refresh_logs(self):
        if hasattr(self, "log_text"):
            self._set_text(self.log_text, _read_last_lines(PIPELINE_LOG, 300))
            self.log_text.see("end")

    def _schedule_log_tail(self):
        self.refresh_logs()
        self.after(2000, self._schedule_log_tail)

    def _poll_log_queue(self):
        try:
            while True:
                kind, payload = self.log_q.get_nowait()
                if kind == "line":
                    if hasattr(self, "fetch_log"):
                        self.fetch_log.configure(state="normal")
                        self.fetch_log.insert("end", payload + "\n")
                        self.fetch_log.see("end")
                elif kind == "done":
                    code, cmd_name = payload
                    ok = (code == 0)
                    msg = f"{cmd_name} selesai." if ok else f"{cmd_name} gagal (exit {code})."
                    self.set_busy(False, msg)
                    self._set_status("SYSTEM READY" if ok else "ERROR", msg, error=not ok)
                    if not ok:
                        messagebox.showerror("Roman", msg)
        except queue.Empty:
            pass
        self.after(120, self._poll_log_queue)

    def _run_cmd(self, args, name):
        if self.busy:
            messagebox.showinfo("Roman", "Masih ada proses yang berjalan.")
            return
        if not PY.exists():
            messagebox.showerror("Python tidak ditemukan", f"Tidak ada venv Python:\n{PY}\n\nBuat venv dulu.")
            return
        cmd = [str(PY), "-u"] + [str(a) for a in args]
        self.set_busy(True, f"Menjalankan: {name}")
        self._append_fetch_log(f">>> {name}: {' '.join(cmd[2:])}")

        def worker():
            try:
                proc = subprocess.Popen(cmd, cwd=str(BASE_DIR), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        text=True, encoding="utf-8", errors="replace", creationflags=CREATE_NO_WINDOW)
                self.proc = proc
                assert proc.stdout is not None
                for line in proc.stdout:
                    self.log_q.put(("line", line.rstrip()))
                code = proc.wait()
            except Exception as e:
                self.log_q.put(("line", f"[GUI ERROR] {e}"))
                code = 1
            finally:
                self.proc = None
            self.log_q.put(("done", (code, name)))

        threading.Thread(target=worker, daemon=True).start()

    def _append_fetch_log(self, line):
        if hasattr(self, "fetch_log"):
            self.fetch_log.configure(state="normal")
            self.fetch_log.insert("end", line + "\n")
            self.fetch_log.see("end")

    def load_manual_urls(self):
        if not MANUAL_URLS_FILE.exists():
            messagebox.showinfo("manual_urls.txt", f"Belum ada file:\n{MANUAL_URLS_FILE}")
            return
        try: txt = MANUAL_URLS_FILE.read_text(encoding="utf-8")
        except Exception as e: messagebox.showerror("Gagal baca", str(e)); return
        self.fetch_text.delete("1.0", "end"); self.fetch_text.insert("1.0", txt)
        self._set_status("SYSTEM READY", f"Loaded {MANUAL_URLS_FILE.name}")

    def save_manual_urls(self):
        txt = self.fetch_text.get("1.0", "end").strip()
        if not txt: messagebox.showwarning("Kosong", "Isi link dulu sebelum disimpan."); return
        try:
            MANUAL_URLS_FILE.parent.mkdir(parents=True, exist_ok=True)
            MANUAL_URLS_FILE.write_text(txt + "\n", encoding="utf-8")
            self._set_status("SYSTEM READY", f"Disimpan ke {MANUAL_URLS_FILE}")
        except Exception as e: messagebox.showerror("Gagal simpan", str(e))

    def _parse_links(self):
        links = []
        for line in self.fetch_text.get("1.0", "end").splitlines():
            line = line.strip()
            if line and not line.startswith("#"): links.append(line)
        seen = set(); out = []
        for l in links:
            if l not in seen: seen.add(l); out.append(l)
        return out

    def run_fetch(self):
        self._run_cmd([str(SCRIPTS_DIR / "fetch.py")], "Fetch")

    def run_fetch_links(self):
        links = self._parse_links()
        if not links:
            messagebox.showwarning("Link kosong", "Tempel minimal 1 link VOD/clip di kotak Fetch.")
            return
        tmp = Path(tempfile.gettempdir()) / "roman_gui_urls.txt"
        tmp.write_text("\n".join(links) + "\n", encoding="utf-8")
        code = (
            "import sys, pathlib\n"
            "urls_path = pathlib.Path(sys.argv[1])\n"
            f"sys.path.insert(0, r'{str(SCRIPTS_DIR)}')\n"
            "import fetch\n"
            "fetch.CONFIG['manual_urls_file'] = str(urls_path)\n"
            "fetch.CONFIG['source'] = 'manual'\n"
            "urls = [l.strip() for l in urls_path.read_text(encoding='utf-8').splitlines() if l.strip() and not l.strip().startswith('#')]\n"
            "ok = 0\n"
            "for url in urls:\n"
            "    print(f'[GUI] Fetching: {url}')\n"
            "    try:\n"
            "        r = fetch.download_clip(url, source='manual')\n"
            "        if r: ok += 1\n"
            "    except Exception as e:\n"
            "        print(f'[GUI] ERROR: {e}')\n"
            "print(f'[GUI] Done. downloaded={ok}/{len(urls)}')\n"
            "sys.exit(0 if ok > 0 else 1)\n"
        )
        self._run_cmd(["-c", code, str(tmp)], "Fetch Links")

    def run_find_moments_only(self):
        links = self._parse_links()
        if not links: messagebox.showwarning("Link kosong", "Tempel link VOD/clip dulu."); return
        url = links[0]
        self._run_cmd([str(SCRIPTS_DIR / "find_moments.py"), url], f"Find Moments ({url[:60]})")

    # ---------- process actions ----------
    def run_process_pending(self):
        self._run_cmd([str(SCRIPTS_DIR / "process.py")], "Process Pending")

    def run_process_selected(self):
        sel = self.raw_target_var.get()
        if not sel or sel == "Semua raw pending":
            self.run_process_pending(); return
        self._run_cmd([str(SCRIPTS_DIR / "process.py"), "--file", str(RAW_DIR / sel)], f"Process {sel}")

    # ---------- hook action ----------
    def run_hook(self):
        target = self.hook_target_var.get()
        if not target or target.startswith("(belum"):
            messagebox.showwarning("Target kosong", "Tidak ada video ready untuk di-hook.")
            return
        text = self.hook_text.get("1.0", "end").strip()
        if not text:
            messagebox.showwarning("Hook kosong", "Isi hook text dulu.")
            return
        self._run_cmd([str(SCRIPTS_DIR / "add_hook.py"), str(READY_DIR / target), text], f"Hook {target}")

    # ---------- upload action ----------
    def run_upload(self):
        target = self.upload_target_var.get()
        args = [str(SCRIPTS_DIR / "upload.py")]
        if target and not target.startswith("(auto"):
            sub, name = target.split("/", 1)
            base = FINAL_DIR if sub == "final" else READY_DIR
            args += ["--file", str(base / name)]
        else:
            base = FINAL_DIR if FINAL_DIR.exists() and list(FINAL_DIR.glob("*.mp4")) else READY_DIR
            pending = sorted([p for p in base.glob("*.mp4") if p.is_file()], key=lambda x: x.stat().st_mtime, reverse=True)
            if pending: args += ["--file", str(pending[0])]
        if self.no_cooldown_var.get():
            args.append("--no-cooldown")
        self._run_cmd(args, "Upload")

    # ---------- close ----------
    def _on_close(self):
        if self.busy and self.proc and self.proc.poll() is None:
            if not messagebox.askyesno("Proses berjalan", "Pipeline masih berjalan. Tetap tutup?"):
                return
            try: self.proc.terminate()
            except Exception: pass
        self.destroy()


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
